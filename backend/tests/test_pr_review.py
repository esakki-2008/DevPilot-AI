from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_review_pr_requires_positive_pr_number():
    response = client.post(
        "/api/assistant/review-pr",
        json={"repository_url": "https://github.com/example/project", "pr_number": 0},
    )
    assert response.status_code == 422


def test_review_pr_returns_human_approval_gate(monkeypatch):
    async def fake_review(repository_url, pr_number, github_token, gemini_api_key):
        return {
            "repository": "example/project",
            "pull_request": pr_number,
            "summary": "One concrete issue found.",
            "risk_level": "medium",
            "findings": [],
            "suggested_tests": ["Cover empty input."],
            "fix_diff": "",
            "status": "review_proposal_only",
            "requires_human_approval": True,
            "writes_performed": False,
            "tests_executed": False,
        }

    monkeypatch.setattr("app.api.assistant.review_pull_request", fake_review)
    response = client.post(
        "/api/assistant/review-pr",
        json={"repository_url": "https://github.com/example/project", "pr_number": 7},
        headers={"X-GitHub-Token": "user-github-token", "X-Gemini-Api-Key": "user-gemini-key"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "review_proposal_only"
    assert body["requires_human_approval"] is True
    assert body["writes_performed"] is False
    assert body["tests_executed"] is False


def test_review_json_parser_rejects_malformed_response():
    from app.services.pr_review import _extract_json

    try:
        _extract_json("not json")
    except ValueError as exc:
        assert "invalid response" in str(exc)
    else:
        raise AssertionError("Malformed model output should be rejected")


def test_review_pr_requires_user_owned_provider_keys():
    response = client.post(
        "/api/assistant/review-pr",
        json={"repository_url": "https://github.com/example/project", "pr_number": 7},
    )
    assert response.status_code == 401
    assert "own Gemini" in response.json()["detail"]


def test_assistant_requires_user_gemini_key():
    response = client.post(
        "/api/assistant/ask",
        json={"question": "Explain this function"},
    )
    assert response.status_code == 503
    assert "your own Gemini API key" in response.json()["detail"]
