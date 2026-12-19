"""Server-only Gemini text provider; fixed endpoint and sanitized errors."""
import asyncio
import hashlib
import logging
import os
import random
import re
from time import monotonic

import httpx

from heritage_ai.common import quota, quota_detail
from heritage_ai.common.config import config
from heritage_ai.common.provider_key import KEY_NAME, current_key

BASE = "https://generativelanguage.googleapis.com/v1beta/openai"
CHAT_URL = f"{BASE}/chat/completions"
MODEL_URL = f"{BASE}/models"
logger = logging.getLogger(__name__)


class GeminiError(RuntimeError):
    def __init__(self, message: str, status: int = 503, retry_after: int | None = None,
                 reason: str = "unavailable"):
        self.reason = reason
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after


def configured() -> bool:
    return bool(current_key())


def model_name() -> str:
    model = os.getenv("GEMINI_TEXT_MODEL", config("guide")["text_model"]).strip()
    if not re.fullmatch(r"[a-zA-Z0-9._/-]+", model):
        raise GeminiError("Invalid Gemini model configuration.", reason="configuration")
    return model


async def available_models() -> set[str]:
    key = current_key()
    if not key:
        raise GeminiError(f"{KEY_NAME} is not configured on the server.", reason="missing_key")
    try:
        async with httpx.AsyncClient(timeout=config("guide")["timeout_seconds"]) as client:
            response = await client.get(MODEL_URL, headers={"Authorization": f"Bearer {key}"})
    except httpx.HTTPError as error:
        logger.warning("Gemini model listing transport failure: %s", type(error).__name__)
        raise GeminiError("Could not reach Gemini to check model access.",
                          reason="network") from None
    if response.status_code in {401, 403}:
        raise GeminiError("Gemini rejected the API key or model access.", reason="access")
    if not response.is_success:
        raise GeminiError("Could not check available Gemini models.")
    try:
        return {item["id"].removeprefix("models/") for item in response.json()["data"]}
    except (ValueError, KeyError, TypeError):
        raise GeminiError("Gemini returned an invalid model list.") from None


async def generate(model: str, parts: list[dict], instruction: str,
                   generation: dict | None = None) -> str:
    if any(set(part) != {"text"} or not isinstance(part["text"], str) for part in parts):
        raise GeminiError("Only textual context is allowed in AI generation requests.", 400)
    if model != model_name():
        raise GeminiError("Unexpected Gemini model.", 400)
    settings = generation or {}
    if set(settings) - {"schema", "max_tokens", "temperature"}:
        raise GeminiError("Unsupported generation settings.", 400)
    payload = {"model": model, "messages": [
        {"role": "system", "content": instruction},
        {"role": "user", "content": "\n".join(part["text"] for part in parts)}],
        "temperature": settings.get("temperature", 0),
        "max_tokens": settings.get("max_tokens", 512),
    }
    if "schema" in settings:
        payload["response_format"] = {"type": "json_schema", "json_schema": {
            "name": "museum_guide_answer", "strict": True, "schema": settings["schema"]}}
    result = await request(payload)
    try:
        choice = result["choices"][0]
        content = choice["message"]["content"]
        if choice["finish_reason"] != "stop" or not isinstance(content, str) or not content:
            raise ValueError("Incomplete output")
        return content
    except (ValueError, KeyError, IndexError, TypeError):
        raise GeminiError("Gemini returned no complete text response. Please rephrase.",
                          reason="incomplete") from None


def check_window(scope: str) -> None:
    blocked = quota.remaining(scope)
    if blocked:
        seconds, message = blocked
        raise GeminiError(message, 429, seconds, "cooldown")
    backoff = quota.remaining("transient:" + scope)
    if backoff:
        raise GeminiError("Waiting for Gemini retry window.", 503, backoff[0], "retry_wait")


async def request(payload: dict) -> dict:
    if set(payload) - {"model", "messages", "temperature", "max_tokens",
                        "response_format"}:
        raise GeminiError("Unsupported AI request fields.", 400)
    if any(message.get("role") not in {"system", "user"} or
           not isinstance(message.get("content"), str) for message in payload["messages"]):
        raise GeminiError("Only textual messages are allowed.", 400)
    model = payload["model"]
    key = current_key()
    if not key:
        raise GeminiError(f"{KEY_NAME} is not configured on the server.", reason="missing_key")
    scope = f"{model}:{hashlib.sha256(key.encode()).hexdigest()}"
    check_window(scope)
    timeout = config("guide")["timeout_seconds"]
    started = monotonic()
    try:
        # One shared deadline, including backoff, below the browser's 60s timeout.
        async with asyncio.timeout(timeout), httpx.AsyncClient(timeout=timeout) as client:
            for attempt in range(1, 4):
                response = await client.post(CHAT_URL,
                    headers={"Authorization": f"Bearer {key}"}, json=payload)
                elapsed = monotonic() - started
                if response.is_success:
                    logger.info("Gemini model=%s attempt=%d http=%d elapsed_ms=%d",
                                model, attempt, response.status_code, elapsed * 1000)
                    break
                delay = quota_detail.retry_seconds(response.headers.get("retry-after"))
                transient = response.status_code in {502, 503, 504}
                if transient and delay:
                    quota.register("transient:" + scope, str(delay))
                base = 2 ** (attempt - 1)
                wait = max(delay or 0, random.uniform(base, base * 1.5))
                retry = (transient and attempt < 3 and wait <= 8
                         and elapsed + wait + 5 < timeout
                         and ("retry-after" not in response.headers or delay is not None))
                logger.warning("Gemini model=%s attempt=%d http=%d elapsed_ms=%d "
                               "retry_after=%s next_wait=%.2f", model, attempt,
                               response.status_code, elapsed * 1000, delay, wait if retry else 0)
                if not retry:
                    break
                await asyncio.sleep(wait)
                if current_key() != key:
                    break
                check_window(scope)
    except (TimeoutError, httpx.TimeoutException):
        raise GeminiError("Gemini timed out.", 504, reason="timeout") from None
    except httpx.HTTPError as error:
        logger.warning("Gemini generation transport failure: %s", type(error).__name__)
        raise GeminiError(
            "The server could not connect to Gemini. "
            "Check the server's network access and try again.", reason="network"
        ) from None
    if response.status_code == 429:
        info = quota_detail.parse(response)
        seconds = info["retry_after"] or 60
        message = quota_detail.message(info, model, seconds)
        quota.register(scope, str(seconds), message)
        logger.warning("Gemini rate limit model=%s retry_after=%s", model, seconds)
        raise GeminiError(message, 429, seconds, "rate_limit")
    if response.status_code in {401, 403, 404}:
        raise GeminiError("Gemini rejected the API key or model access.", reason="access")
    if response.status_code == 400:
        raise GeminiError("Gemini rejected the text request. Check model and schema settings.",
                          reason="request_rejected")
    if not response.is_success:
        status = response.status_code
        reason = f"http_{status}" if status in {502, 503, 504} else "provider_error"
        seconds = quota_detail.retry_seconds(response.headers.get("retry-after"))
        raise GeminiError("Gemini request failed.", retry_after=seconds, reason=reason)
    try:
        return response.json()
    except ValueError:
        raise GeminiError("Gemini returned an invalid response.",
                          reason="invalid_response") from None

