import importlib.util
import os
from pathlib import Path

from heritage_ai.common.config import model_path


class SpeechError(RuntimeError):
    def __init__(self, message: str, status: int = 503):
        super().__init__(message)
        self.status = status


def speech_status() -> dict:
    stt = model_path("HERITAGE_STT_MODEL_PATH")
    engine = os.getenv("HERITAGE_TTS_ENGINE", "piper").strip().lower()
    voices = {}
    if engine == "libra":
        from heritage_ai.speech.libra import available

        voices = {language: available() for language in ("ar", "en")}
    else:
        for language in ("ar", "en"):
            path = model_path(f"HERITAGE_TTS_{language.upper()}_PATH")
            voices[language] = bool(path and path.is_file()
                                    and Path(str(path) + ".json").is_file()
                                    and importlib.util.find_spec("piper"))
    return {"stt_configured": bool(stt and stt.is_dir()
                                   and importlib.util.find_spec("faster_whisper")),
            "tts_configured": voices, "engine": f"faster-whisper/{engine}",
            "device": "cpu",
            "profiles": ["default", "narrator", "gentle"] if engine == "libra" else ["default"],
            "automatic_downloads": False}
