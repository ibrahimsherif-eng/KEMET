"""Offline Libra TTS inference; weights must be provisioned under local/."""
import importlib.util
import io
import os
from functools import lru_cache
from pathlib import Path

from heritage_ai.common.config import model_path
from heritage_ai.speech.runtime import SpeechError
from heritage_ai.speech.speech_text import spoken_arabic

REQUIRED = ("config.json", "tokenizer.json", "onnx/talker.onnx",
            "onnx/predictor.onnx", "onnx/decoder.onnx")
PROFILES = {"narrator": ("omar", "documentary"), "gentle": ("nina", "calm")}


def voice_settings(language: str, profile: str) -> tuple[str, str]:
    if profile in PROFILES:
        return PROFILES[profile]
    if profile != "default":
        raise SpeechError("Unknown voice profile.", 422)
    return (os.getenv(f"HERITAGE_TTS_{language.upper()}_VOICE",
                      "aliya" if language == "ar" else "nina").strip().lower(), "warm")


def configured_path() -> Path | None:
    path = model_path("HERITAGE_TTS_LIBRA_PATH")
    return path if path and all((path / name).is_file() for name in REQUIRED) else None


def available() -> bool:
    return bool(configured_path() and importlib.util.find_spec("libra_tts")
                and importlib.util.find_spec("onnxruntime")
                and importlib.util.find_spec("soundfile")
                and importlib.util.find_spec("num2words"))


@lru_cache(maxsize=1)
def load_model(path: str):
    from libra_tts import LibraTTS

    return LibraTTS(model=path, backend="onnx", threads=8)


def synthesize(text: str, language: str, profile: str = "default") -> bytes:
    path = configured_path()
    if not path or not available():
        raise SpeechError("The local Libra voice is unavailable. Install the quality TTS "
                          "dependencies and check HERITAGE_TTS_LIBRA_PATH.")
    voice, style = voice_settings(language, profile)
    try:
        model = load_model(str(path))
        if voice not in model.voices:
            raise SpeechError(f"The configured {language} Libra voice is unavailable.")
        speech = spoken_arabic(text) if language == "ar" else text
        audio = model.synthesize(speech, lang=language, voice=voice, style=style)
        if not len(audio):
            raise ValueError("Empty speech")
        import soundfile as sf
        output = io.BytesIO()
        sf.write(output, audio, model.sample_rate, format="WAV", subtype="PCM_16")
        return output.getvalue()
    except SpeechError:
        raise
    except Exception:
        raise SpeechError("Local Libra speech generation failed. Check the configured model "
                          "and available memory.") from None
