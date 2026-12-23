import hashlib
import hmac
import json

from fastapi import APIRouter, Header, HTTPException, Request
from app.core.config import settings

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


def verify_github_signature(body: bytes, signature: str | None, secret: str | None) -> bool:
    if not secret or not signature or not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


@router.post("/github", status_code=202)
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
        return {"accepted": True, "queued": False, "reason": "event_not_supported"}
    try:
        json.loads(body)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook JSON.") from exc
    # A shared webhook cannot safely select one user's BYOK credentials.
    # Automatic reviews stay disabled until per-user webhook ownership is available.
    if settings.auto_review_on_webhook:
        raise HTTPException(status_code=503, detail="Automatic webhook reviews are disabled in BYOK mode until per-user webhook ownership is configured.")
    return {"accepted": True, "queued": False, "reason": "byok_manual_review_required"}
