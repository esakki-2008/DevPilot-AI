from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_change_proposal_requires_provider_key():
    response = client.post(
        "/api/assistant/propose-change",
        json={"task": "Add input validation", "file_path": "src/example.py", "code": "def run():\n    pass\n"},
    )
    assert response.status_code == 503
    assert "your own Gemini API key" in response.json()["detail"]

def test_change_proposal_rejects_oversized_source():
    response = client.post(
        "/api/assistant/propose-change",
        json={"task": "Add input validation", "file_path": "src/example.py", "code": "x" * 16001},
    )
    assert response.status_code == 422
def test_change_proposal_returns_review_only_result(monkeypatch):
    async def fake_ask_gemini(prompt, code="", api_key=None):
        assert "untrusted data" in prompt
        return "Rationale: improve validation.\n\n```diff\n--- a/src/example.py\n+++ b/src/example.py\n@@ -1 +1,2 @@\n+if not value:\n+    raise ValueError('required')\n```\n\nTests: cover empty input. Risks: confirm caller contract."

    monkeypatch.setattr("app.api.assistant.ask_gemini", fake_ask_gemini)
    response = client.post(
        "/api/assistant/propose-change",
        json={"task": "Add input validation", "file_path": "src/example.py", "code": "def run(value):\n    return value\n"},
        headers={"X-Gemini-Api-Key": "user-gemini-key"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "proposal_only"
    assert body["requires_human_review"] is True
    assert body["file_path"] == "src/example.py"
    assert "```diff" in body["proposal"]