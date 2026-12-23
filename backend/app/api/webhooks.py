import hashlib
import hmac
import json

import httpx

from fastapi import APIRouter, Header, HTTPException, Request

from app.core.config import settings
from app.services.pr_publish import publish_pull_request_review
from app.services.pr_review import review_pull_request

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


def verify_github_signature(body: bytes, signature: str | None, secret: str | None) -> bool:
    if not secret or not signature or not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


@router.post("/github")
async def github_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
    x_github_event: str | None = Header(default=None),
) -> dict:
    body = await request.body()
    if len(body) > 1_000_000:
        raise HTTPException(status_code=413, detail="Webhook payload is too large.")
    if not verify_github_signature(body, x_hub_signature_256, settings.github_webhook_secret):
        raise HTTPException(status_code=401, detail="Invalid GitHub webhook signature.")
    if x_github_event != "pull_request":
        return {"accepted": True, "processed": False, "reason": "event_not_supported"}

    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook JSON.") from exc
    action = payload.get("action")
    if action not in {"opened", "reopened", "synchronize"}:
        return {"accepted": True, "processed": False, "reason": "action_not_supported"}
    if not settings.auto_review_on_webhook:
        return {"accepted": True, "processed": False, "reason": "automatic_review_disabled"}
    if not settings.github_token or not settings.gemini_api_key:
        raise HTTPException(status_code=503, detail="Automatic reviews require GITHUB_TOKEN and GEMINI_API_KEY.")

    repository_url = (payload.get("repository") or {}).get("html_url")
    pr_number = (payload.get("pull_request") or {}).get("number")
    if not isinstance(repository_url, str) or not isinstance(pr_number, int):
        raise HTTPException(status_code=400, detail="Webhook payload is missing repository or pull request details.")

    try:
        review = await review_pull_request(repository_url, pr_number)
        published = await publish_pull_request_review(repository_url, pr_number, review)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 403:
            raise HTTPException(status_code=429, detail="GitHub denied the automatic review or rate limit was reached.") from exc
        raise HTTPException(status_code=502, detail="GitHub could not publish the automatic review.") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail="Could not connect to GitHub.") from exc
    return {
        "accepted": True,
        "processed": True,
        "pull_request": pr_number,
        "review_risk": review.get("risk_level"),
        "inline_comments_posted": published["inline_comments_posted"],
        "review_url": published["review_url"],
    }
