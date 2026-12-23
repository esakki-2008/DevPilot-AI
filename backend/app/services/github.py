import re
from urllib.parse import urlparse
import httpx

GITHUB_API = "https://api.github.com"
MAX_FILES = 80
MAX_FILE_BYTES = 120_000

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

async def inspect_repository(url: str) -> dict:
    owner, name = parse_github_url(url)
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    async with httpx.AsyncClient(timeout=15.0, headers=headers, follow_redirects=True) as client:
        response = await client.get(f"{GITHUB_API}/repos/{owner}/{name}")
        if response.status_code == 404:
            raise ValueError("Repository not found or not publicly accessible.")
        response.raise_for_status()
        repo = response.json()
        if repo.get("private"):
            raise ValueError("Private repositories require a GitHub App connection, which is not configured yet.")
        branch = repo.get("default_branch", "main")
        tree_response = await client.get(f"{GITHUB_API}/repos/{owner}/{name}/git/trees/{branch}?recursive=1")
        tree_response.raise_for_status()
        tree = tree_response.json().get("tree", [])
        blobs = [item for item in tree if item.get("type") == "blob" and item.get("size", 0) <= MAX_FILE_BYTES]
        extensions = (".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rb", ".php", ".yml", ".yaml")
        selected = [item for item in blobs if item.get("path", "").lower().endswith(extensions)][:MAX_FILES]
        findings = []
        for item in selected:
            path = item["path"]
            raw = await client.get(f"https://raw.githubusercontent.com/{owner}/{name}/{branch}/{path}")
            if raw.status_code != 200:
                continue
            for line_no, line in enumerate(raw.text[:MAX_FILE_BYTES].splitlines(), 1):
                stripped = line.strip()
                if "TODO" in stripped or "FIXME" in stripped:
                    findings.append({"severity":"info","title":"Unresolved code marker","detail":stripped[:220],"file":path,"line":line_no})
                credential = re.search(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{16,}", stripped)
                if credential and not path.endswith(".example"):
                    findings.append({"severity":"high","title":"Possible hardcoded credential","detail":"A credential-like assignment was detected. Verify and rotate any exposed secret.","file":path,"line":line_no})
                if len(findings) >= 60: break
            if len(findings) >= 60: break
        langs_response = await client.get(f"{GITHUB_API}/repos/{owner}/{name}/languages")
        languages = langs_response.json() if langs_response.status_code == 200 else {}
        return {"full_name":repo.get("full_name",f"{owner}/{name}"),"description":repo.get("description"),"default_branch":branch,"stars":repo.get("stargazers_count",0),"language":repo.get("language"),"files_scanned":len(selected),"findings":findings,"languages":languages}
