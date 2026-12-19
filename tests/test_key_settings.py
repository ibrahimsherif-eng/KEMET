"""A local browser may change the key without exposing it in API replies."""
from fastapi.testclient import TestClient

from backend import key_settings
from backend.main import app


def test_save_replace_and_remove_key(monkeypatch, tmp_path):
    path = tmp_path / ".env"
    path.write_text("HERITAGE_MODEL_PATH=local/models/gem-best.pt\n"
                    "GEMINI_API_KEY=legacy-test-only\n", encoding="utf-8")
    monkeypatch.setattr(key_settings, "ENV_FILE", path)
    monkeypatch.delenv("KEMET_AI_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "legacy-test-only")
    client = TestClient(app)
    origin = {"Origin": "http://127.0.0.1:8000"}
    assert client.get("/api/settings/ai-key").json() == {"configured": True}
    assert client.get("/api/settings/gemini").json() == {"configured": True}
    for value in ("AIzaTestFirst123", "AIzaTestSecond456"):
        response = client.put("/api/settings/ai-key", headers=origin, json={"key": value})
        assert response.status_code == 200 and response.json() == {"configured": True}
        assert value not in response.text
        saved = path.read_text(encoding="utf-8")
        assert saved.count("KEMET_AI_API_KEY=") == 1
        assert "GEMINI_API_KEY=" not in saved
        assert "HERITAGE_MODEL_PATH=local/models/gem-best.pt" in saved
    assert "AIzaTestFirst123" not in path.read_text(encoding="utf-8")
    assert client.delete("/api/settings/ai-key", headers=origin).json() == {"configured": False}
    assert not key_settings.configured()
    assert "KEMET_AI_API_KEY=\n" in path.read_text(encoding="utf-8")


def test_legacy_route_and_invalid_origin(monkeypatch, tmp_path):
    path = tmp_path / ".env"
    monkeypatch.setattr(key_settings, "ENV_FILE", path)
    monkeypatch.delenv("KEMET_AI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = TestClient(app)
    for headers in ({}, {"Origin": "https://other.example"}):
        assert client.put("/api/settings/ai-key", headers=headers,
                          json={"key": "AIzaTestFirst123"}).status_code == 403
        assert client.delete("/api/settings/ai-key", headers=headers).status_code == 403
    response = client.put("/api/settings/ai-key", headers={"Origin": "http://localhost:8001"},
                          json={"key": "bad key\n"})
    assert response.status_code == 422
    assert not path.exists()
    assert client.put("/api/settings/gemini", headers={"Origin": "http://localhost:8001"},
                      json={"key": "legacy-route-works"}).status_code == 200
    assert "KEMET_AI_API_KEY=legacy-route-works" in path.read_text(encoding="utf-8")
