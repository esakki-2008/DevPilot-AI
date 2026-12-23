# DevPilot AI

An AI-assisted software engineering workspace for repository intelligence, safer code changes, and human-reviewed delivery.

## Current release: v0.5.0 — GitHub PR automation preview

### Available now
- Responsive React + TypeScript engineering dashboard.
- FastAPI backend with health endpoint and interactive OpenAPI docs.
- Gemini-powered code Q&A, code proposals, repository AI analysis and PR review use each user's own Gemini API key (BYOK).
- Public GitHub repository inspection: repository metadata, default branch, star count, language statistics, and a bounded source-file scan.
- Basic static signals for TODO/FIXME markers and possible hardcoded credential assignments.
- **AI code-change proposal panel** in the dashboard, backed by `POST /api/assistant/propose-change`. Submit a task, target file path, and current file contents to receive a proposed rationale, unified diff, suggested tests, and risks for human review.
- **AI Pull Request Reviewer + Auto-Fix preview** at `POST /api/assistant/review-pr`. Submit the GitHub repository URL already entered in the dashboard and an open PR number to review up to 20 changed files, receive evidence-backed findings, suggested regression tests, and an optional unified fix proposal.
- GitHub Actions CI workflow for backend tests and frontend production build.
- Explicit, protected GitHub PR review publishing: a separate user action re-runs the review and posts a `COMMENT` review with inline findings only when the finding line is present in the current diff.
- Signed GitHub `pull_request` webhook endpoint for `opened`, `reopened`, and `synchronize` events. Automatic publishing is disabled by default.

### Still outstanding
User accounts, server-side encrypted credential vault, OAuth-based GitHub connection, persistent usage metering, paid subscriptions, team workspaces, durable per-user webhooks and isolated test execution. The webhook is an MVP integration without a durable job queue or persistent delivery ledger. Publishing creates a COMMENT review only; it never approves or merges.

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

## Bring Your Own Keys (BYOK)\n\nEach user supplies their own Gemini API key and GitHub fine-grained personal access token in the dashboard's API connections panel. The frontend keeps both only in page memory and sends them to the backend in request headers over HTTPS; the backend does not persist them. Refreshing or closing the page clears them. Never use this feature over plain HTTP on a public network, never paste keys into chat, and never commit keys. Gemini keys are sent only to Google's Gemini API by the backend. GitHub tokens are sent only to GitHub API endpoints by the backend.\n\nGemini: use a Google AI Studio key with Gemini API access. GitHub: use a fine-grained token scoped only to intended repositories, with Metadata read and Pull requests read; add Contents read/write only if you want DevPilot to create a proposed fix branch and follow-up PR. Publishing a review requires Pull requests write. Do not grant broader permissions than needed.\n\nThis first BYOK implementation is session-only. User accounts, encrypted persistent credential storage, OAuth-based GitHub connection and per-user entitlements are not yet implemented.

GitHub webhook signature verification remains configurable with `GITHUB_WEBHOOK_SECRET`. Automatic webhook review is disabled in BYOK mode because a shared webhook cannot safely select an individual user's credentials. Manual reviews use the credentials entered by the user in the dashboard.

### Propose a code change

Send a JSON request to `POST /api/assistant/propose-change`:

```json
{
  "task": "Add input validation and clearer error handling",
  "file_path": "src/example.py",
  "code": "def process(value):\\n    return value.strip()\\n"
}
```

The response includes `proposal`, `file_path`, `status: proposal_only`, and `requires_human_review: true`. Review the generated diff manually. This endpoint does not apply it.

## Deploy on Render (free-tier blueprint)

1. Push this branch to GitHub and open the repository in Render.
2. Choose **New + → Blueprint** and select this repository.
3. Review the two services from `render.yaml` (FastAPI API + static frontend) and apply the blueprint.
4. Add `GEMINI_API_KEY` to the API service environment if you want AI features enabled. The key is optional; without it, repository inspection still works.
5. If you change the frontend's public URL, update `CORS_ORIGINS` on the API service to the exact HTTPS origin and redeploy.

Free web services may spin down when idle; the first request after inactivity can take longer. Render availability and free-tier limits are controlled by Render.

## Security and limitations

- Public repository scanning is read-only. Authenticated private repository reads use the GitHub token supplied with the current request.
- The scan is intentionally bounded (up to 80 selected source/config files; individual files up to 120 KB). It is a lightweight heuristic, not a complete security audit; findings can be false positives or missed issues.
- Do not paste secrets into the repository URL or commit local environment files.
- Repository code is not executed. Any future test runner must use isolated, resource-limited sandboxes.
- AI-generated proposals can be incorrect or unsafe. Inspect every diff and run appropriate tests before adopting it.
- GitHub write actions and pull requests will require explicit user approval and least-privilege permissions.
- GitHub's unauthenticated API rate limits apply to public repository scans.

## Roadmap

1. Foundation and repository intelligence — implemented on the foundation branch.
2. AI code-change proposal workflow — implemented as a proposal-only dashboard panel and API.
3. GitHub App authentication and private repository access.
4. Patch application, diff review, and human-approved pull requests.
5. Isolated verification, usage limits, and deployment hardening.

## License

To be decided.

## Whole-repository file discovery (incremental)
Repository inspection now returns a bounded inventory of up to 500 supported source/configuration files, in addition to the existing 80-file heuristic scan. Users can select a discovered file and load its contents into the proposal workflow through `POST /api/repositories/file`. This endpoint is read-only, accepts only relative supported source paths, rejects traversal attempts, and limits proposal file content to 16 KB. Large/binary files and files beyond the listing cap are excluded; this is an incremental codebase-ingestion step, not yet a full AI audit.


## Whole-repository analysis (preview)

The dashboard's **Full codebase analysis** action calls `POST /api/repositories/analyze`. It builds a bounded read-only inventory, inspects up to 80 supported source/configuration files (maximum 40 KB per file and 600 KB total), and reports:
- A transparent heuristic health score and severity counts.
- File/line evidence for selected risky patterns and TODO/FIXME markers.
- Architecture entry-point signals, dependency manifests, test paths, README presence, CI and deployment-file signals.
- An optional Gemini engineering review when `GEMINI_API_KEY` is configured on the backend. The prompt treats repository content as untrusted evidence and asks the model to cite paths and separate observations from hypotheses.

The score is a prioritization heuristic, not a certified quality or security rating. This feature does not resolve transitive dependencies, run static-analysis engines, execute tests, validate runtime behavior, or prove deployment readiness. The API reports when its file coverage is truncated. Public repositories only; private GitHub App access is not implemented.


The analysis inventory also extracts direct dependencies from supported `package.json` and `requirements.txt` files and reports heuristic API-route, database-library, and authentication-library signals. These are discovery hints only; they do not establish that a component is configured securely or that a dependency is vulnerability-free.


## AI Pull Request Reviewer + Auto-Fix (preview)

1. Enter a public GitHub repository URL in the dashboard.
2. Enter the number of an open pull request from that repository.
3. DevPilot fetches the PR metadata and changed-file patches from GitHub's public API.
4. Gemini reviews the bounded diff and returns a summary, severity-ranked findings, file/line evidence where available, suggested regression tests, and an optional unified patch.
5. Inspect and copy the proposed patch manually. Nothing is applied automatically.

Safety and coverage boundaries:
- Open PRs in repositories accessible to the configured GitHub token are supported for PR review. Public repository scanning remains public-only. Fork-origin PR diffs may be reviewed as untrusted input; no code is executed.
- Reviews are bounded to 20 changed files and 45,000 diff characters; files without text patches may be skipped. The response reports truncation.
- PR titles, descriptions, paths, and diffs are treated as untrusted data in the model prompt. Findings are validated against the fetched changed-file list.
- AI findings and patches may be wrong. Review every item and run tests yourself before adopting a patch.
- This preview does not write to branches, execute tests, approve PRs, or merge PRs. A separate protected action can publish a COMMENT review.
- GitHub App installation, authenticated private-repository support, durable webhook processing, and a separately confirmed patch-application flow remain future work.


## GitHub PR automation setup (v0.5.0 preview)

### Publish inline review comments manually

1. Configure the backend-only `GITHUB_TOKEN` with fine-grained permissions for each repository you want to review: **Metadata: read**, **Pull requests: read/write**, and **Contents: read/write** for approved patch branches. Grant access only to repositories you intend DevPilot to review.
2. Set a long random `GITHUB_PUBLISH_KEY` on the backend. This is a shared admin gate for the current single-workspace preview, not multi-user authentication.
3. Set `GEMINI_API_KEY` on the backend.
4. In the dashboard, inspect the repository, enter a PR number, and run the review.
5. Enter the publish action key and explicitly choose **Publish review comments to GitHub**. DevPilot re-runs the review, checks that the PR head has not changed, validates each finding line against the current diff, and posts a GitHub `COMMENT` review. It never approves or merges.
6. To apply the suggested one-file patch, use **Create fix branch + PR**. DevPilot checks the PR head SHA and exact patch context, creates a new branch from the reviewed PR head, commits only the changed file, and opens a follow-up PR targeting the original PR branch. This requires Contents read/write and Pull requests read/write. It does not run tests or merge.

### Configure automatic PR review

1. Set `GITHUB_WEBHOOK_SECRET` on the backend to a long random secret.
2. In GitHub repository **Settings → Webhooks**, add `https://YOUR-API-HOST/api/webhooks/github`.
3. Choose **application/json**, enter the same webhook secret, and subscribe only to **Pull requests**.
4. Keep `AUTO_REVIEW_ON_WEBHOOK=false` initially and send a test event. Confirm GitHub receives HTTP 202 and the endpoint rejects invalid signatures.
5. Only after validating the setup, set `AUTO_REVIEW_ON_WEBHOOK=true`. Supported actions are opened, reopened, and synchronize. The webhook posts a non-approval COMMENT review.

Webhook signature verification is retained, but automatic processing is intentionally disabled in BYOK mode until per-user webhook subscriptions and durable job ownership exist.

### Not yet a complete SaaS

No real payment checkout, subscription state, per-user quotas, user authentication, team billing, encrypted credential vault, or production account isolation is implemented. Do not advertise paid plans as active until those systems and webhook-backed entitlement checks are implemented and tested. Render deployment also requires connecting the repository and adding the secrets above in the Render dashboard.
