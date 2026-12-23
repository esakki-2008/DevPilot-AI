from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_assistant_requires_provider_key():
    response = client.post("/api/assistant/ask", json={"question":"Explain this function"})
    assert response.status_code == 503
    assert "your own Gemini API key" in response.json()["detail"]
