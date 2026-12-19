"""Voice routes, bounded inputs, and safe provider failures."""
from collections import deque
from time import monotonic
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from heritage_ai.common.config import config
from heritage_ai.common.gemini import GeminiError, configured, model_name
from heritage_ai.rag.guide import fallback, local_answer, respond
from heritage_ai.rag.knowledge import load_knowledge
from heritage_ai.speech import SpeechError, neural, speech_status, synthesize, transcribe

recent: deque[float] = deque()


def guard(request: Request):
    origin = request.headers.get("origin")
    allowed = set(config("backend")["allowed_origins"]) | {
        f"http://{host}:{port}"
        for host in ("127.0.0.1", "localhost") for port in (8000, 8001, 8002)}
    if origin and origin not in allowed:
        raise HTTPException(403, "This origin cannot use the voice guide.")
    now = monotonic()
    while recent and recent[0] <= now - 60:
        recent.popleft()
    if len(recent) >= 60:
        raise HTTPException(429, "Too many voice requests. Please wait a minute.")
    recent.append(now)


router = APIRouter(prefix="/api", dependencies=[Depends(guard)])


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=2500)


class GuideRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    artifact_id: str = Field(min_length=1, max_length=150)
    question: str = Field(min_length=1, max_length=1000)
    language: Literal["ar", "en"] = "ar"
    history: list[Turn] = Field(default_factory=list, max_length=8)
    image_evidence: Literal["model_candidate", "visual_reference"] | None = None
    local_only: bool = False


class SpeechRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=2500)
    language: Literal["ar", "en"] = "ar"
    profile: Literal["default", "narrator", "gentle"] = "default"
    engine: Literal["local", "neural"] = "local"


@router.get("/guide/status")
def status():
    speech = speech_status()
    voice_available = speech["stt_configured"] and all(speech["tts_configured"].values())
    return {"configured": configured(), "provider": "gemini" if configured() else "local",
            "model": model_name(), "voice": "local", "voice_available": voice_available,
            "text_available": True, "speech": speech, "neural_available": neural.available(),
            "knowledge": "gemini" if configured() else "registered_sources", "stores_audio": False}


@router.post("/guide")
async def guide(body: GuideRequest):
    if body.artifact_id not in load_knowledge()[0]:
        raise HTTPException(404, "Artifact not found.")
    if body.local_only or not configured():
        reply = local_answer(body.artifact_id, body.question, body.language, body.image_evidence)
        reply.setdefault("provider_status", "local_only" if body.local_only else "missing_key")
        return reply
    try:
        return await respond(body.artifact_id, body.question, body.language,
                             [turn.model_dump() for turn in body.history], body.image_evidence)
    except GeminiError as error:
        if error.status in {429, 503, 504}:
            return fallback(body.artifact_id, body.question, body.language,
                            body.image_evidence, error)
        raise HTTPException(error.status, str(error), headers={
            "Retry-After": str(error.retry_after)} if error.retry_after else None) from None


@router.post("/speech/transcribe")
async def transcription(request: Request, language: Literal["ar", "en"] | None = None):
    mime = request.headers.get("content-type", "").split(";")[0].lower()
    if mime not in {"audio/webm", "audio/wav", "audio/mp4", "audio/ogg"}:
        raise HTTPException(415, "Use WebM, WAV, MP4, or Ogg audio.")
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > config("guide")["max_audio_bytes"]:
            raise HTTPException(413, "Audio recording is too large.")
    if len(data) < 32:
        raise HTTPException(400, "Audio recording is empty or invalid.")
    try:
        return {"transcript": await transcribe(bytes(data), mime, language)}
    except SpeechError as error:
        raise HTTPException(error.status, str(error)) from None


@router.post("/speech/synthesize")
async def speech(body: SpeechRequest):
    try:
        if body.engine == "neural":
            audio = await neural.synthesize(body.text, body.language, body.profile)
        else:
            audio = await synthesize(body.text, body.language, body.profile)
    except SpeechError as error:
        raise HTTPException(error.status, str(error)) from None
    return Response(audio, media_type="audio/mpeg" if body.engine == "neural" else "audio/wav",
                    headers={"Cache-Control": "no-store"})
