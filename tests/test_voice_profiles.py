import asyncio
import io
import wave

from fastapi.testclient import TestClient

from backend import guide
from backend.main import app
from heritage_ai import speech
from heritage_ai.common import speech_cache
from heritage_ai.speech import libra


def wav():
    output = io.BytesIO()
    with wave.open(output, 'wb') as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(24000)
        audio.writeframes(b'\x00\x00' * 100)
    return output.getvalue()


def test_profiles_do_not_share_cached_audio(monkeypatch, tmp_path):
    monkeypatch.setenv('HERITAGE_TTS_ENGINE', 'libra')
    for name in libra.REQUIRED:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'fixture')
    monkeypatch.setattr(libra, 'configured_path', lambda: tmp_path)
    calls = []

    def synthesize(text, language, profile):
        calls.append((language, profile))
        return wav()

    monkeypatch.setattr(libra, 'synthesize', synthesize)
    speech_cache.cache.clear()
    try:
        for profile in ('narrator', 'gentle', 'narrator'):
            assert asyncio.run(speech.synthesize('Hello', 'en', profile)) == wav()
        assert calls == [('en', 'narrator'), ('en', 'gentle')]
    finally:
        speech_cache.cache.clear()


def test_route_passes_profile_and_rejects_unknown_profile(monkeypatch):
    guide.recent.clear()

    async def synthesize(text, language, profile):
        assert (text, language, profile) == ('Hello', 'en', 'narrator')
        return wav()

    monkeypatch.setattr(guide, 'synthesize', synthesize)
    client = TestClient(app)
    payload = {'text': 'Hello', 'language': 'en', 'profile': 'narrator'}
    response = client.post('/api/speech/synthesize', json=payload)
    assert response.status_code == 200 and response.content == wav()
    payload['profile'] = 'unknown'
    assert client.post('/api/speech/synthesize', json=payload).status_code == 422
