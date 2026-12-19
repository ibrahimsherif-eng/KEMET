import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from heritage_ai.common import gemini


def test_missing_key_and_model_configuration(monkeypatch):
    monkeypatch.delenv("KEMET_AI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert not gemini.configured()
    with pytest.raises(gemini.GeminiError, match="KEMET_AI_API_KEY"):
        asyncio.run(gemini.generate(gemini.model_name(), [{"text": "question"}], "system"))
    monkeypatch.setenv("GEMINI_TEXT_MODEL", "bad model")
    with pytest.raises(gemini.GeminiError, match="model configuration"):
        gemini.model_name()


def test_models_and_structured_completion_contract(monkeypatch):
    monkeypatch.setenv("KEMET_AI_API_KEY", "secret-test-only")
    requests = []
    def handle(request):
        requests.append(request)
        assert request.url.host == "generativelanguage.googleapis.com"
        assert request.url.path.startswith("/v1beta/openai/")
        assert request.headers["Authorization"] == "Bearer secret-test-only"
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": "models/" + gemini.model_name()}]})
        body = json.loads(request.content)
        assert body["max_tokens"] == 512
        assert body["model"] == gemini.model_name()
        assert body["response_format"]["json_schema"]["strict"] is True
        assert body["messages"][0]["role"] == "system"
        assert body["messages"][1]["content"] == "question"
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {
            "content": '{"artifact_id":"x","fact_indices":[],"command":"answer"}'}}]})
    original = httpx.AsyncClient
    monkeypatch.setattr(gemini.httpx, "AsyncClient", lambda **kw: original(
        transport=httpx.MockTransport(handle), **kw))
    assert gemini.model_name() in asyncio.run(gemini.available_models())
    result = asyncio.run(gemini.generate(gemini.model_name(), [{"text": "question"}], "system",
                                      {"schema": {"type": "object"}}))
    assert json.loads(result)["artifact_id"] == "x"
    assert len(requests) == 2
    with TestClient(app) as client:
        status = client.get("/api/guide/status").json()
    assert status["provider"] == "gemini" and status["configured"]


def test_incomplete_and_invalid_response_are_sanitized(monkeypatch):
    monkeypatch.setenv("KEMET_AI_API_KEY", "secret-test-only")
    async def bad(_):
        return {"choices": [{"finish_reason": "length", "message": {"content": "secret"}}]}
    monkeypatch.setattr(gemini, "request", bad)
    with pytest.raises(gemini.GeminiError, match="no complete text") as error:
        asyncio.run(gemini.generate(gemini.model_name(), [{"text": "question"}], "system"))
    assert "secret-test-only" not in str(error.value)


def test_legacy_key_fallback_and_explicit_empty_new_key(monkeypatch):
    monkeypatch.delenv("KEMET_AI_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "legacy-test-only")
    assert gemini.configured()
    monkeypatch.setenv("KEMET_AI_API_KEY", "")
    assert not gemini.configured()
