"""Optional online neural speech. Only spoken text leaves the local server."""
import asyncio
import hashlib
import importlib.util
from collections import OrderedDict
from time import monotonic

from heritage_ai.nlp.pipeline import prepare_response
from heritage_ai.speech.runtime import SpeechError

VOICES = {
    'en': {'narrator': 'en-US-GuyNeural', 'gentle': 'en-US-JennyNeural'},
    'ar': {'narrator': 'ar-EG-ShakirNeural', 'gentle': 'ar-EG-SalmaNeural'},
}
cache: OrderedDict[str, tuple[float, bytes]] = OrderedDict()


def available() -> bool:
    return importlib.util.find_spec('edge_tts') is not None


async def synthesize(text: str, language: str, profile: str = 'narrator') -> bytes:
    text = prepare_response(text)
    if language not in VOICES or profile not in {'default', 'narrator', 'gentle'}:
        raise SpeechError('Unsupported neural voice selection.', 422)
    if not text or len(text) > 2500:
        raise SpeechError('Speech text must contain 1-2500 characters.', 422)
    if not available():
        raise SpeechError('Online neural speech is not installed. Choose the offline voice.')
    voice = VOICES[language]['narrator' if profile == 'default' else profile]
    key = hashlib.sha256(f'{voice}:{text}'.encode()).hexdigest()
    for expired in list(cache):
        if cache[expired][0] <= monotonic():
            del cache[expired]
    if key in cache:
        cache.move_to_end(key)
        return cache[key][1]
    try:
        import edge_tts

        async with asyncio.timeout(25):
            data = bytearray()
            async for chunk in edge_tts.Communicate(text, voice, rate='-3%').stream():
                if chunk['type'] == 'audio':
                    data.extend(chunk['data'])
                    if len(data) > 8 * 1024 * 1024:
                        raise SpeechError('Speech is too long. Ask for a shorter answer.', 422)
        if not data:
            raise ValueError('No audio')
        raw = bytes(data)
        cache[key] = (monotonic() + 900, raw)
        while len(cache) > 24 or sum(len(v[1]) for v in cache.values()) > 16 * 1024 * 1024:
            cache.popitem(last=False)
        return raw
    except SpeechError:
        raise
    except Exception:
        raise SpeechError('The online voice is unavailable. '
                          'Use the offline voice or retry.') from None
