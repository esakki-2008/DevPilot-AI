from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings

client = TestClient(app)

def test_assistant_requires_provider_key(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", None)
    response = client.post("/api/assistant/ask", json={"question":"Explain this function"})
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]
