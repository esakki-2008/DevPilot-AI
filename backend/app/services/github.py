import base64
import re
from urllib.parse import quote, unquote, urlparse
import httpx

GITHUB_API = "https://api.github.com"
MAX_FILES = 80
MAX_FILE_BYTES = 120_000
MAX_PROPOSAL_BYTES = 16_000
SOURCE_EXTENSIONS = (".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rb", ".php", ".yml", ".yaml", ".json", ".html", ".css", ".sql", ".sh", ".rs", ".cs", ".cpp", ".c", ".h", ".swift", ".kt", ".vue", ".svelte")

def parse_github_url(value: str) -> tuple[str, str]:
    parsed = urlparse(value)
    if parsed.hostname not in {"github.com", "www.github.com"}:
        raise ValueError("Only github.com repository URLs are supported.")
    parts = [p for p in parsed.path.strip("/").split("/") if p]
    if len(parts) < 2 or parts[0] in {"settings", "orgs", "marketplace"}:
        raise ValueError("Enter a repository URL like https://github.com/owner/repository.")
    owner, name = parts[0], parts[1].removesuffix(".git")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", owner) or not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
        raise ValueError("The repository URL contains an invalid owner or name.")
    return owner, name

def validate_repo_path(path: str) -> str:
    candidate = path
    for _ in range(3):
        candidate = unquote(candidate)
    if not candidate or candidate.startswith(("/", "\\") ) or "\x00" in candidate or "\\" in candidate:
        raise ValueError("Choose a valid relative repository file path.")
    parts = candidate.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise ValueError("Repository file paths cannot contain traversal segments.")
    if not candidate.lower().endswith(SOURCE_EXTENSIONS):
        raise ValueError("This file type is not supported for source inspection.")
    return candidate

async def inspect_repository(url: str, github_token: str | None = None) -> dict:
    owner, name = parse_github_url(url)
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"
    async with httpx.AsyncClient(timeout=15.0, headers=headers, follow_redirects=True) as client:
        response = await client.get(f"{GITHUB_API}/repos/{owner}/{name}")
        if response.status_code == 404:
            raise ValueError("Repository not found or not publicly accessible.")
        response.raise_for_status()
        repo = response.json()
        if repo.get("private"):
            raise ValueError("Private repository source scanning is not supported yet. Private PR review uses your connected GitHub token.")
        branch = repo.get("default_branch", "main")
        tree_response = await client.get(f"{GITHUB_API}/repos/{owner}/{name}/git/trees/{quote(branch, safe='') }?recursive=1")
        tree_response.raise_for_status()
        tree_payload = tree_response.json()
        tree = tree_payload.get("tree", [])
        blobs = [item for item in tree if item.get("type") == "blob" and item.get("size", 0) <= MAX_FILE_BYTES]
        supported = [item for item in blobs if item.get("path", "").lower().endswith(SOURCE_EXTENSIONS)]
        selected = supported[:MAX_FILES]
        findings = []
        # Raw source downloads are public and do not need the user's GitHub API token.
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as raw_client:
            for item in selected:
                path = item["path"]
                raw = await raw_client.get(f"https://raw.githubusercontent.com/{owner}/{name}/{quote(branch, safe='')}/{quote(path, safe='/')}")
                if raw.status_code != 200:
                    continue
                for line_no, line in enumerate(raw.text[:MAX_FILE_BYTES].splitlines(), 1):
                    stripped = line.strip()
                    if "TODO" in stripped or "FIXME" in stripped:
                        findings.append({"severity":"info","title":"Unresolved code marker","detail":stripped[:220],"file":path,"line":line_no})
                    credential = re.search(r'(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*[A-Za-z0-9_-]{16,}', stripped)
                    if credential and not path.endswith(".example"):
                        findings.append({"severity":"high","title":"Possible hardcoded credential","detail":"A credential-like assignment was detected. Verify and rotate any exposed secret.","file":path,"line":line_no})
                    if len(findings) >= 60: break
                if len(findings) >= 60: break
        langs_response = await client.get(f"{GITHUB_API}/repos/{owner}/{name}/languages")
        languages = langs_response.json() if langs_response.status_code == 200 else {}
        return {"full_name":repo.get("full_name",f"{owner}/{name}"),"description":repo.get("description"),"default_branch":branch,"stars":repo.get("stargazers_count",0),"language":repo.get("language"),"files_scanned":len(selected),"findings":findings,"languages":languages,"files":[{"path":item["path"],"size":item.get("size",0)} for item in supported[:500]],"file_list_truncated":len(supported)>500 or bool(tree_payload.get("truncated"))}

async def fetch_repository_file(url: str, path: str, ref: str | None = None, github_token: str | None = None) -> dict:
    owner, name = parse_github_url(url)
    safe_path = validate_repo_path(path)
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"
    encoded_path = quote(safe_path, safe="/")
    async with httpx.AsyncClient(timeout=15.0, headers=headers, follow_redirects=True) as client:
        response = await client.get(f"{GITHUB_API}/repos/{owner}/{name}/contents/{encoded_path}", params={"ref": ref} if ref else {})
        if response.status_code == 404:
            raise ValueError("The selected file was not found or is not accessible with this GitHub token.")
        response.raise_for_status()
        payload = response.json()
        if payload.get("type") != "file" or payload.get("size", MAX_PROPOSAL_BYTES + 1) > MAX_PROPOSAL_BYTES:
            raise ValueError("Only text source files up to 16 KB can be loaded into a proposal.")
        if payload.get("encoding") != "base64":
            raise ValueError("GitHub did not return a supported text encoding for this file.")
        try:
            content = base64.b64decode(payload.get("content", ""), validate=False).decode("utf-8")
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError("The selected file is not valid UTF-8 text.") from exc
        if len(content.encode("utf-8")) > MAX_PROPOSAL_BYTES:
            raise ValueError("The selected file exceeds the 16 KB proposal limit.")
        return {"path": safe_path, "content": content, "size": len(content.encode("utf-8")), "ref": ref}
