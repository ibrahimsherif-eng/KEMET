"""Bounded Gemini rate-limit cooldown per model; no automatic request retry."""
import math
from time import monotonic

cooldowns: dict[str, tuple[float, str]] = {}


def remaining(model: str) -> tuple[int, str] | None:
    state = cooldowns.get(model)
    if state and state[0] > monotonic():
        return math.ceil(state[0] - monotonic()), state[1]
    cooldowns.pop(model, None)
    return None


def register(model: str, header: str | None, message: str | None = None) -> tuple[int, str]:
    try:
        seconds = max(1, min(86400, math.ceil(float(header)))) if header else 60
    except (ValueError, OverflowError):
        seconds = 60
    message = message or f"Gemini rate limit reached. Try again in {seconds} seconds."
    cooldowns[model] = (monotonic() + seconds, message)
    return seconds, message
