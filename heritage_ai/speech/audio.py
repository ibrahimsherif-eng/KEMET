"""Bound compressed input and decoded samples before model inference."""
import io

import numpy as np

from heritage_ai.common.config import config
from heritage_ai.speech.runtime import SpeechError


def decode_audio(data: bytes, mime: str) -> np.ndarray:
    if mime not in {"audio/webm", "audio/wav", "audio/mp4", "audio/ogg"}:
        raise SpeechError("Unsupported audio format.", 415)
    if not 32 <= len(data) <= config("guide")["max_audio_bytes"]:
        raise SpeechError("Audio recording is empty or too large.", 400)
    try:
        import av
    except ImportError:
        raise SpeechError("Install the local speech dependencies (.[speech]).") from None
    limit = 16000 * 30
    chunks, count = [], 0
    try:
        with av.open(io.BytesIO(data)) as container:
            if len(container.streams.audio) != 1:
                raise SpeechError("Provide exactly one audio stream.", 400)
            resampler = av.AudioResampler(format="fltp", layout="mono", rate=16000)
            for frame in container.decode(audio=0):
                for converted in resampler.resample(frame):
                    samples = converted.to_ndarray().reshape(-1)
                    count += samples.size
                    if count > limit:
                        raise SpeechError("Recording must be at most 30 seconds.", 413)
                    chunks.append(samples)
            for converted in resampler.resample(None):
                samples = converted.to_ndarray().reshape(-1)
                count += samples.size
                chunks.append(samples)
        if count > limit:
            raise SpeechError("Recording must be at most 30 seconds.", 413)
        if count < 1600:
            raise SpeechError("Recording is too short or empty.", 400)
        audio = np.concatenate(chunks).astype(np.float32)
        if not np.isfinite(audio).all():
            raise ValueError("Non-finite samples")
        return audio
    except SpeechError:
        raise
    except Exception:
        raise SpeechError("Cannot decode this audio recording.", 400) from None
