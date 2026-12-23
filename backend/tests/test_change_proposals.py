from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings

client = TestClient(app)

def test_change_proposal_requires_provider_key(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", None)
    response = client.post(
        "/api/assistant/propose-change",
        json={"task": "Add input validation", "file_path": "src/example.py", "code": "def run():\n    pass\n"},
    )
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]

def test_change_proposal_rejects_oversized_source():
    response = client.post(
        "/api/assistant/propose-change",
        json={"task": "Add input validation", "file_path": "src/example.py", "code": "x" * 16001},
    )
    assert response.status_code == 422