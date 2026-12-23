# DevPilot AI

An AI-assisted software engineering workspace for repository intelligence, safer code changes, and human-reviewed delivery.

## Current release: foundation (v0.2.0)

### Available now
- Responsive React + TypeScript engineering dashboard.
- FastAPI backend with health endpoint and interactive OpenAPI docs.
- Optional Gemini-powered code Q&A endpoint and dashboard panel (requires your own API key; free-tier quotas and provider terms apply).
- Public GitHub repository inspection: repository metadata, default branch, star count, language statistics, and a bounded source-file scan.
- Basic static signals for TODO/FIXME markers and possible hardcoded credential assignments.
- GitHub Actions CI workflow for backend tests and frontend production build.

### Not implemented yet
AI chat/review, private-repository installation, code patch generation, isolated test execution, pull-request creation, user accounts, billing, and team workspaces. The dashboard labels these as planned rather than presenting them as working features.

## Architecture

- `frontend/` — React, Vite, TypeScript, Lucide icons.
- `backend/` — FastAPI, Pydantic Settings, HTTPX.
- `.github/workflows/ci.yml` — backend and frontend CI.

## Run locally

### Backend (Python 3.11+)

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API: http://127.0.0.1:8000  
Health: http://127.0.0.1:8000/api/health  
Interactive API docs: http://127.0.0.1:8000/docs

### Frontend (Node.js 20+)

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open http://localhost:5173. On Windows PowerShell, copy the environment file with `Copy-Item .env.example .env`.

Set `VITE_API_URL` if the backend is hosted somewhere other than `http://127.0.0.1:8000/api`.

For AI assistance, add your Gemini API key to `backend/.env` as `GEMINI_API_KEY=...`. Create/manage keys in Google AI Studio. The key is used only by the backend and must never be added to frontend variables or committed to Git.

## Deploy on Render (free-tier blueprint)

1. Push this branch to GitHub and open the repository in Render.
2. Choose **New + → Blueprint** and select this repository.
3. Review the two services from `render.yaml` (FastAPI API + static frontend) and apply the blueprint.
4. Add `GEMINI_API_KEY` to the API service environment if you want the AI assistant enabled. The key is optional; without it, repository inspection still works.
5. If you change the frontend's public URL, update `CORS_ORIGINS` on the API service to the exact HTTPS origin and redeploy.

Free web services may spin down when idle; the first request after inactivity can take longer. Render availability and free-tier limits are controlled by Render.

## Security and limitations

- The current scanner only inspects public GitHub repositories and never writes to them.
- The scan is intentionally bounded (up to 80 selected source/config files; individual files up to 120 KB). It is a lightweight heuristic, not a complete security audit; findings can be false positives or missed issues.
- Do not paste secrets into the repository URL or commit local environment files.
- Repository code is not executed. Any future test runner must use isolated, resource-limited sandboxes.
- GitHub write actions and pull requests will require explicit user approval and least-privilege permissions.
- GitHub's unauthenticated API rate limits apply to public repository scans.

## Roadmap

1. Foundation and repository intelligence — in progress.
2. GitHub App authentication and private repository access.
3. AI-powered explanations and review using a configurable provider adapter.
4. Patch proposals, diff review, and human-approved pull requests.
5. Isolated verification, usage limits, and deployment hardening.

## License

To be decided.
