import hashlib
import hmac
import json
import logging

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request

from app.core.config import settings
from app.services.pr_publish import publish_pull_request_review
from app.services.pr_review import review_pull_request

router = APIRouter(prefix="/webhooks", tags=["webhooks"])
logger = logging.getLogger(__name__)


def verify_github_signature(body: bytes, signature: str | None, secret: str | None) -> bool:
    if not secret or not signature or not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


async def process_pull_request_event(repository_url: str, pr_number: int) -> None:
    try:
        review = await review_pull_request(repository_url, pr_number)
        result = await publish_pull_request_review(repository_url, pr_number, review)
        logger.info(
            "DevPilot automatic PR review published: repository=%s pr=%s comments=%s url=%s",
            review.get("repository"), pr_number, result.get("inline_comments_posted"), result.get("review_url"),
        )
    except Exception:
        logger.exception("DevPilot automatic PR review failed for %s#%s", repository_url, pr_number)


@router.post("/github", status_code=202)
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str | None = Header(default=None),
    x_github_event: str | None = Header(default=None),
) -> dict:
    body = await request.body()
    if len(body) > 1_000_000:
        raise HTTPException(status_code=413, detail="Webhook payload is too large.")
    if not verify_github_signature(body, x_hub_signature_256, settings.github_webhook_secret):
        raise HTTPException(status_code=401, detail="Invalid GitHub webhook signature.")
    if x_github_event != "pull_request":
        return {"accepted": True, "queued": False, "reason": "event_not_supported"}

    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook JSON.") from exc
    action = payload.get("action")
    if action not in {"opened", "reopened", "synchronize"}:
        return {"accepted": True, "queued": False, "reason": "action_not_supported"}
    if not settings.auto_review_on_webhook:
        return {"accepted": True, "queued": False, "reason": "automatic_review_disabled"}
    if not settings.github_token or not settings.gemini_api_key:
        raise HTTPException(status_code=503, detail="Automatic reviews require GITHUB_TOKEN and GEMINI_API_KEY.")

    repository_url = (payload.get("repository") or {}).get("html_url")
    pr_number = (payload.get("pull_request") or {}).get("number")
    if not isinstance(repository_url, str) or not isinstance(pr_number, int):
        raise HTTPException(status_code=400, detail="Webhook payload is missing repository or pull request details.")

    background_tasks.add_task(process_pull_request_event, repository_url, pr_number)
    return {"accepted": True, "queued": True, "pull_request": pr_number}
