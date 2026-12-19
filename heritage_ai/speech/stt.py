from functools import lru_cache
from threading import Lock

import numpy as np

from heritage_ai.nlp.pipeline import clean_text, tokenize
from heritage_ai.speech.audio import decode_audio
from heritage_ai.speech.runtime import SpeechError, model_path

lock = Lock()
HINTS = {
    "en": "Kemet, museum, artifact.",
    "ar": ("كيمت، المتحف، القطعة. مم صنعت هذه القطعة؟ "
           "احكيلي عن، مين، معمول، إيه، أنهي عصر، بتستخدم في إيه، اتعملت."),
}


def accepted_text(segments, language: str) -> str:
    parts = []
    for segment in segments:
        # Dropping just one uncertain segment could remove a name or negation.
        if not (segment.no_speech_prob < 0.6 and segment.avg_logprob > -1.0
                and getattr(segment, "compression_ratio", 0) < 2.4):
            return ""
        parts.append(segment.text)
    text = clean_text(" ".join(parts))
    words = tokenize(text)
    if not words or words == tokenize(HINTS[language]):
        return ""
    # Only a standalone spoken greeting. Never replace names inside questions.
    if language == "en" and words == ["hey", "gammett"]:
        return "Hey, Kemet!"
    return text


@lru_cache(maxsize=1)
def load_model(path: str):
    try:
        from faster_whisper import WhisperModel
        return WhisperModel(path, device="cpu", compute_type="int8", local_files_only=True)
    except Exception:
        raise SpeechError("Cannot load local STT. Install .[speech] and configure a multilingual "
                          "faster-whisper model directory.") from None


def transcribe_local(data: bytes, mime: str, language: str | None = None) -> str:
    if language not in {None, "ar", "en"}:
        raise SpeechError("Supported speech languages are Arabic and English.", 422)
    audio = decode_audio(data, mime)
    if float(np.sqrt(np.mean(audio ** 2))) < 0.001:
        return ""
    path = model_path("HERITAGE_STT_MODEL_PATH")
    if not path or not path.is_dir():
        raise SpeechError("Set HERITAGE_STT_MODEL_PATH to a local multilingual model directory.")
    with lock:
        model = load_model(str(path))
        try:
            segments, info = model.transcribe(
                audio, language=language, beam_size=3, temperature=0.0,
                hotwords=HINTS.get(language), condition_on_previous_text=False,
                vad_filter=True, vad_parameters={"min_speech_duration_ms": 160,
                                                 "speech_pad_ms": 400})
            if info.language not in {"ar", "en"}:
                raise SpeechError("Detected language is unsupported; use Arabic or English.", 422)
            text = accepted_text(segments, info.language)
            if len(text) > 1000:
                raise SpeechError("Speech is too long; please use a shorter question.", 422)
            return text
        except SpeechError:
            raise
        except Exception:
            raise SpeechError("Local transcription failed. Check the model and audio.") from None
