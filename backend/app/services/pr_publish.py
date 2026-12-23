import re

import httpx

from app.core.config import settings
from app.services.github import GITHUB_API, parse_github_url


def diff_new_side_lines(patch: str) -> set[int]:
    """Return line numbers represented on the new side of a unified diff."""
    valid: set[int] = set()
    new_line = 0
    in_hunk = False
    for line in patch.splitlines():
        if line.startswith("@@"):
            match = re.search(r"\\+(\\d+)(?:,\\d+)?", line)
            if not match:
                in_hunk = False
                continue
            new_line = int(match.group(1))
            in_hunk = True
            continue
        if not in_hunk or line.startswith("\\"):
            continue
        if line.startswith("+++"):
            continue
        if line.startswith("+"):
            valid.add(new_line)
            new_line += 1
        elif line.startswith("-"):
            continue
        else:
            valid.add(new_line)
            new_line += 1
    return valid


async def publish_pull_request_review(repository_url: str, pr_number: int, review: dict) -> dict:
    if not settings.github_token:
        raise ValueError("GitHub review publishing is not configured. Add GITHUB_TOKEN to the backend environment.")
    owner, name = parse_github_url(repository_url)
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {settings.github_token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "DevPilot-AI-PR-Reviewer",
    }
    async with httpx.AsyncClient(timeout=25.0, headers=headers) as client:
        files_response = await client.get(
            f"{GITHUB_API}/repos/{owner}/{name}/pulls/{pr_number}/files",
            params={"per_page": 100, "page": 1},
        )
        files_response.raise_for_status()
        line_map = {
            item.get("filename"): diff_new_side_lines(item.get("patch", ""))
            for item in files_response.json()
            if item.get("filename") and isinstance(item.get("patch"), str)
        }
        comments = []
        skipped = 0
        for finding in review.get("findings", []):
            path = finding.get("file")
            line = finding.get("line")
            if path not in line_map or not isinstance(line, int) or line not in line_map[path]:
                skipped += 1
                continue
            body = (
                f"**{str(finding.get('severity', 'info')).upper()} — {str(finding.get('title', 'Review finding'))[:180]}**\n\n"
                f"{str(finding.get('explanation', ''))[:1200]}"
            )
            suggested = finding.get("suggested_fix")
            if suggested:
                body += f"\n\n**Suggested fix:** {str(suggested)[:1000]}"
            comments.append({"path": path, "line": line, "side": "RIGHT", "body": body[:6000]})

        pr_response = await client.get(f"{GITHUB_API}/repos/{owner}/{name}/pulls/{pr_number}")
        pr_response.raise_for_status()
        head_sha = pr_response.json().get("head", {}).get("sha")
        if not head_sha or head_sha != review.get("head_sha"):
            raise ValueError("The pull request changed after analysis. Run the review again before publishing comments.")

        summary = (
            f"## DevPilot AI review\n\n**Risk:** {str(review.get('risk_level', 'unknown')).upper()}\n\n"
            f"{str(review.get('summary', 'Review completed.'))[:1800]}\n\n"
            f"Inline findings posted: {len(comments)}. Findings skipped because their line was not present in the diff: {skipped}.\n\n"
            "_AI-generated review. Verify findings and run tests before merging._"
        )
        payload = {
            "commit_id": head_sha,
            "event": "COMMENT",
            "body": summary,
            "comments": comments,
        }
        response = await client.post(f"{GITHUB_API}/repos/{owner}/{name}/pulls/{pr_number}/reviews", json=payload)
        response.raise_for_status()
        result = response.json()
        return {
            "published": True,
            "review_id": result.get("id"),
            "review_url": result.get("html_url"),
            "inline_comments_posted": len(comments),
            "findings_skipped": skipped,
            "status": "published_comment_review",
        }
