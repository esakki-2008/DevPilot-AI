from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.health import router as health_router
from app.api.repositories import router as repositories_router
from app.api.assistant import router as assistant_router
from app.api.webhooks import router as webhooks_router

app = FastAPI(title=settings.app_name, version="0.5.0", description="Repository intelligence and safe engineering workflows.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=False, allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Authorization", "Content-Type", "X-Hub-Signature-256", "X-GitHub-Event", "X-Gemini-Api-Key", "X-GitHub-Token"])
app.include_router(health_router, prefix=settings.api_prefix)
app.include_router(repositories_router, prefix=settings.api_prefix)
app.include_router(assistant_router, prefix=settings.api_prefix)
app.include_router(webhooks_router, prefix=settings.api_prefix)

@app.get("/")
async def root() -> dict[str, str]:
    return {"name": settings.app_name, "status": "running", "docs": "/docs"}
