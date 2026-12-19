"""Local speech facade: no provider transport or automatic model downloads."""
import asyncio

from heritage_ai.speech.runtime import SpeechError, speech_status
from heritage_ai.speech.stt import transcribe_local
from heritage_ai.speech.tts import synthesize_local

__all__ = ["SpeechError", "speech_status", "transcribe", "synthesize"]


async def transcribe(audio: bytes, mime: str, language: str | None = None) -> str:
    return await asyncio.to_thread(transcribe_local, audio, mime, language)


async def synthesize(text: str, language: str, profile: str = "default") -> bytes:
    return await asyncio.to_thread(synthesize_local, text, language, profile)
