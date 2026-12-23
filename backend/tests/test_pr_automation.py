import hashlib
import hmac

from app.api.webhooks import verify_github_signature
from app.services.pr_publish import diff_new_side_lines


def test_diff_new_side_lines_tracks_added_and_context_lines():
    patch = "@@ -10,2 +10,3 @@\n keep\n-old\n+new\n tail"
    assert diff_new_side_lines(patch) == {10, 11, 12}


def test_diff_new_side_lines_handles_multiple_hunks():
    patch = "@@ -1 +1,2 @@\n one\n+two\n@@ -9,1 +10,1 @@\n-old\n+new"
    assert diff_new_side_lines(patch) == {1, 2, 10}


def test_webhook_signature_verification_accepts_valid_signature():
    body = b'{"action":"opened"}'
    secret = "test-secret"
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert verify_github_signature(body, "sha256=" + digest, secret)


def test_webhook_signature_verification_rejects_missing_or_invalid_secret():
    assert not verify_github_signature(b"{}", None, "secret")
    assert not verify_github_signature(b"{}", "sha256=bad", "secret")
    assert not verify_github_signature(b"{}", "sha256=anything", None)

from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_publish_review_requires_action_key():
    response = client.post(
        "/api/assistant/publish-review",
        json={"repository_url": "https://github.com/example/project", "pr_number": 1},
    )
    assert response.status_code == 401

def test_github_webhook_rejects_unsigned_request():
    response = client.post(
        "/api/webhooks/github",
        json={"action": "opened"},
        headers={"X-GitHub-Event": "pull_request"},
    )
    assert response.status_code == 401
