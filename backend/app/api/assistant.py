import httpx
from fastapi import APIRouter, HTTPException
from app.schemas import AssistantRequest
from app.services.ai import ask_gemini

router = APIRouter(prefix="/assistant", tags=["assistant"])

@router.post("/ask")
async def ask(request: AssistantRequest) -> dict[str, str]:
    try:
        answer = await ask_gemini(request.question, request.code)
        return {"answer": answer, "provider": "Gemini", "model": "configured server model"}
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail="The AI provider request failed. Check the API key, model, and free-tier quota.") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail="Could not connect to the AI provider.") from exc
