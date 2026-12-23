import httpx
from fastapi import APIRouter, Header, HTTPException
from app.schemas import RepositoryAnalyzeRequest, RepositoryFileRequest, RepositoryInspectRequest
from app.services.github import fetch_repository_file, inspect_repository
from app.services.repository_analysis import analyze_repository

router = APIRouter(prefix="/repositories", tags=["repositories"])

@router.post("/inspect")
async def inspect(request: RepositoryInspectRequest, x_github_token: str | None = Header(default=None)) -> dict:
    try:
        return await inspect_repository(str(request.url), x_github_token)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 403:
            raise HTTPException(status_code=429, detail="GitHub API rate limit reached. Try again later.") from exc
        raise HTTPException(status_code=502, detail="GitHub could not provide repository data.") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail="Could not connect to GitHub. Please retry.") from exc

@router.post("/file")
async def load_file(request: RepositoryFileRequest, x_github_token: str | None = Header(default=None)) -> dict:
    try:
        return await fetch_repository_file(str(request.url), request.path, request.ref, x_github_token)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 403:
            raise HTTPException(status_code=429, detail="GitHub API rate limit reached. Try again later.") from exc
        raise HTTPException(status_code=502, detail="GitHub could not provide the selected file.") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail="Could not connect to GitHub. Please retry.") from exc


@router.post("/analyze")
async def analyze(request: RepositoryAnalyzeRequest, x_github_token: str | None = Header(default=None), x_gemini_api_key: str | None = Header(default=None)) -> dict:
    try:
        return await analyze_repository(str(request.url), request.ref, x_github_token, x_gemini_api_key)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 403:
            raise HTTPException(status_code=429, detail="GitHub API rate limit reached. Try again later.") from exc
        raise HTTPException(status_code=502, detail="GitHub could not provide repository analysis data.") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail="Could not connect to GitHub. Please retry.") from exc
