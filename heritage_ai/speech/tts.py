import hashlib
import io
import os
import wave
from functools import lru_cache
from pathlib import Path
from threading import Lock

from heritage_ai.common import speech_cache
from heritage_ai.nlp.pipeline import prepare_response
from heritage_ai.speech.runtime import SpeechError, model_path

lock = Lock()


@lru_cache(maxsize=2)
def load_voice(path: str, version: tuple):
    try:
        from piper import PiperVoice
        return PiperVoice.load(path, use_cuda=False)
    except Exception:
        raise SpeechError("Cannot load local voice. Install .[speech] and a Piper ONNX voice "
                          "with its matching .onnx.json configuration.") from None


def synthesize_local(text: str, language: str, profile: str = "default") -> bytes:
    if language not in {"ar", "en"}:
        raise SpeechError("Supported speech languages are Arabic and English.", 422)
    text = prepare_response(text)
    if not text or len(text) > 2500:
        raise SpeechError("Speech text must contain 1-2500 characters.", 422)
    if os.getenv("HERITAGE_TTS_ENGINE", "piper").strip().lower() == "libra":
        from heritage_ai.speech import libra

        path = libra.configured_path()
        if not path:
            raise SpeechError("The local Libra voice is unavailable. Check "
                              "HERITAGE_TTS_LIBRA_PATH and its ONNX model files.")
        version = tuple((path / name).stat().st_mtime_ns for name in libra.REQUIRED)
        voice = libra.voice_settings(language, profile)
        key = hashlib.sha256(
            repr(("libra", str(path), version, language, voice, text)).encode()
        ).hexdigest()
        with lock:
            cached = speech_cache.get(key)
            if cached is not None:
                return cached
            raw = libra.synthesize(text, language, profile)
            return speech_cache.put(key, _check_wav(raw))
    if profile != "default":
        raise SpeechError("Voice profiles require the local Libra engine.", 422)
    path = model_path(f"HERITAGE_TTS_{language.upper()}_PATH")
    if not path or not path.is_file() or not Path(str(path) + ".json").is_file():
        name = "Arabic" if language == "ar" else "English"
        raise SpeechError(f"The local {name} Piper voice is unavailable. Check the "
                          f"HERITAGE_TTS_{language.upper()}_PATH model and .onnx.json files.")
    version = (path.stat().st_mtime_ns, Path(str(path) + ".json").stat().st_mtime_ns)
    key = hashlib.sha256(repr((str(path), version, language, text)).encode()).hexdigest()
    with lock:
        cached = speech_cache.get(key)
        if cached is not None:
            return cached
        voice = load_voice(str(path), version)
        try:
            stream = io.BytesIO()
            with wave.open(stream, "wb") as output:
                voice.synthesize_wav(text, output)
            raw = stream.getvalue()
            return speech_cache.put(key, _check_wav(raw))
        except Exception:
            raise SpeechError("Local synthesis failed. Check the configured voice.") from None


def _check_wav(raw: bytes) -> bytes:
    if len(raw) > 16 * 1024 * 1024:
        raise SpeechError("Generated speech is too long; ask for a shorter answer.", 422)
    try:
        with wave.open(io.BytesIO(raw)) as check:
            if not check.getnframes() or check.getnchannels() != 1:
                raise ValueError("Empty or unsupported speech")
    except (wave.Error, ValueError):
        raise SpeechError("Local voice returned invalid audio.") from None
    return raw
