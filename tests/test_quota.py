import asyncio

import httpx
import pytest

from heritage_ai.common import gemini, quota, speech_cache


def test_rate_limit_header_and_cooldown():
    seconds, message = quota.register('test', '12.5')
    assert seconds == 13 and 'Gemini' in message
    assert quota.remaining('test')[0] <= 13
    quota.cooldowns.clear()


def test_cooldown_avoids_repeated_requests_and_is_model_specific(monkeypatch):
    calls = []
    def handle(request):
        calls.append(request.url.path)
        return httpx.Response(429, headers={'retry-after': '60'}, json={'error': {}})
    original = httpx.AsyncClient
    monkeypatch.setenv('KEMET_AI_API_KEY', 'test')
    monkeypatch.setattr(gemini.httpx, 'AsyncClient', lambda **kw: original(
        transport=httpx.MockTransport(handle), **kw))
    quota.cooldowns.clear()
    payload = {'model': 'gemini-3.5-flash-lite', 'messages': [
        {'role': 'user', 'content': 'test'}]}
    for _ in range(2):
        with pytest.raises(gemini.GeminiError) as error:
            asyncio.run(gemini.request(payload))
        assert error.value.retry_after
    assert len(calls) == 1
    assert quota.remaining('other-text-test') is None
    quota.cooldowns.clear()


def test_generated_audio_cache_expires_and_is_bounded(monkeypatch):
    speech_cache.cache.clear()
    monkeypatch.setattr(speech_cache, 'monotonic', lambda: 10)
    speech_cache.put('hello', b'wav')
    assert speech_cache.get('hello') == b'wav'
    for i in range(30):
        speech_cache.put(str(i), b'wav')
    assert len(speech_cache.cache) == 24
    monkeypatch.setattr(speech_cache, 'monotonic', lambda: 10000)
    assert speech_cache.get('29') is None
