# DevPilot AI

AI-assisted software engineering workspace for understanding repositories, planning changes, reviewing diffs, and validating work before a human-approved GitHub pull request.

## Project status

**Milestone 1 — foundation:** in progress. The initial backend scaffold is present. The frontend dashboard, repository analysis, AI changes, isolated test execution, and pull-request workflow are planned and not yet implemented.

## Architecture

- `frontend/` — planned React, Vite, TypeScript dashboard.
- `backend/` — FastAPI service and API routes.
- GitHub integration — least-privilege access; user approval before publishing changes.
- AI provider adapter — free-tier providers initially; API keys remain server-side.

## Backend setup

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Health check: `http://127.0.0.1:8000/api/health`

Copy `backend/.env.example` to `backend/.env` for local configuration. Never commit secrets.

## Safety principles

- Never execute untrusted repository code inside the API process.
- Run tests/builds only in an isolated, resource-limited environment.
- Keep tokens and model API keys on the server.
- Require explicit human approval before creating or merging a pull request.

## License

To be decided.
