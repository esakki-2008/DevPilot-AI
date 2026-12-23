import base64
import re
import uuid
from urllib.parse import quote

import httpx

from app.core.config import settings
from app.services.github import GITHUB_API, parse_github_url

MAX_SOURCE_BYTES = 120_000


def parse_single_file_patch(diff_text: str) -> tuple[str, list[tuple[int, int, list[str], list[str]]]]:
    if len(diff_text) > 12_000 or "\x00" in diff_text:
        raise ValueError("The proposed patch is too large or contains invalid bytes.")
    lines = diff_text.splitlines()
    if sum(line.startswith("diff --git ") for line in lines) != 1:
        raise ValueError("Only a unified diff that changes exactly one file can be applied.")
    old_header = next((line[4:] for line in lines if line.startswith("--- ")), None)
    new_header = next((line[4:] for line in lines if line.startswith("+++ ")), None)
    if not old_header or not new_header or old_header == "/dev/null" or new_header == "/dev/null":
        raise ValueError("New-file, deleted-file, or malformed patches are not supported.")
    old_path = old_header.split("\t", 1)[0]
    new_path = new_header.split("\t", 1)[0]
    if old_path.startswith("a/"):
        old_path = old_path[2:]
    if new_path.startswith("b/"):
        new_path = new_path[2:]
    if old_path != new_path or not old_path or old_path.startswith("/") or "\\" in old_path or "\x00" in old_path:
        raise ValueError("Renames and unsafe patch paths are not supported.")
    if any(part in {"", ".", ".."} for part in old_path.split("/")):
        raise ValueError("The patch contains an unsafe file path.")

    hunk_header = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
    hunks = []
    index = 0
    while index < len(lines):
        match = hunk_header.match(lines[index])
        if not match:
            index += 1
            continue
        old_start = int(match.group(1))
        old_count = int(match.group(2) or "1")
        new_count = int(match.group(4) or "1")
        index += 1
        old_lines: list[str] = []
        new_lines: list[str] = []
        while index < len(lines) and not lines[index].startswith("@@") and not lines[index].startswith("diff --git "):
            line = lines[index]
            if line.startswith("\\"):
                index += 1
                continue
            if line.startswith(" "):
                old_lines.append(line[1:])
                new_lines.append(line[1:])
            elif line.startswith("-"):
                old_lines.append(line[1:])
            elif line.startswith("+"):
                new_lines.append(line[1:])
            else:
                raise ValueError("The proposed patch contains an invalid unified-diff line.")
            index += 1
        if len(old_lines) != old_count or len(new_lines) != new_count:
            raise ValueError("The proposed patch has inconsistent hunk line counts.")
        hunks.append((old_start, old_count, old_lines, new_lines))
    if not hunks:
        raise ValueError("No applicable unified-diff hunks were found.")
    return old_path, hunks


def apply_unified_diff(original_text: str, diff_text: str) -> tuple[str, str]:
    path, hunks = parse_single_file_patch(diff_text)
    original_lines = original_text.splitlines()
    had_trailing_newline = original_text.endswith("\n") or original_text.endswith("\r")
    offset = 0
    for old_start, old_count, old_lines, new_lines in hunks:
        start = old_start - 1 if old_count else old_start
        start += offset
        actual = original_lines[start:start + old_count]
        if actual != old_lines:
            raise ValueError("The proposed patch does not match the current file contents; no changes were made.")
        original_lines[start:start + old_count] = new_lines
        offset += len(new_lines) - old_count
    updated = "\n".join(original_lines)
    if had_trailing_newline:
        updated += "\n"
    if len(updated.encode("utf-8")) > MAX_SOURCE_BYTES:
        raise ValueError("The patched file exceeds the allowed size.")
    return path, updated


async def apply_fix_as_pull_request(repository_url: str, pr_number: int, expected_head_sha: str, fix_diff: str) -> dict:
    if not settings.github_token:
        raise ValueError("GitHub fix application is not configured. Add a fine-grained GITHUB_TOKEN with Contents and Pull requests write access.")
    owner, name = parse_github_url(repository_url)
    repository = f"{owner}/{name}"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {settings.github_token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "DevPilot-AI-Approved-Fix",
    }
    path, _ = parse_single_file_patch(fix_diff)
    encoded_path = quote(path, safe="/")
    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        repo_response = await client.get(f"{GITHUB_API}/repos/{repository}")
        repo_response.raise_for_status()
        pr_response = await client.get(f"{GITHUB_API}/repos/{repository}/pulls/{pr_number}")
        pr_response.raise_for_status()
        pr = pr_response.json()
        if pr.get("state") != "open":
            raise ValueError("Only open pull requests can receive a proposed fix branch.")
        if pr.get("head", {}).get("repo", {}).get("full_name") != repository:
            raise ValueError("Applying fixes to fork-origin PRs is not supported; create a branch in the base repository instead.")
        if pr.get("head", {}).get("sha") != expected_head_sha:
            raise ValueError("The pull request head changed after review. Review the latest revision before applying a fix.")
        files_response = await client.get(
            f"{GITHUB_API}/repos/{repository}/pulls/{pr_number}/files",
            params={"per_page": 100, "page": 1},
        )
        files_response.raise_for_status()
        if path not in {item.get("filename") for item in files_response.json()}:
            raise ValueError("The proposed patch must target a file changed in the reviewed pull request.")

        content_response = await client.get(
            f"{GITHUB_API}/repos/{repository}/contents/{encoded_path}",
            params={"ref": expected_head_sha},
        )
        content_response.raise_for_status()
        content_payload = content_response.json()
        if content_payload.get("type") != "file" or content_payload.get("encoding") != "base64":
            raise ValueError("The selected repository path is not a supported text file.")
        raw_content = base64.b64decode(content_payload.get("content", ""), validate=False)
        if len(raw_content) > MAX_SOURCE_BYTES:
            raise ValueError("The selected source file exceeds the allowed size.")
        try:
            original_text = raw_content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("The selected source file is not valid UTF-8 text.") from exc
        _, updated_text = apply_unified_diff(original_text, fix_diff)

        branch = f"devpilot/fix-pr-{pr_number}-{uuid.uuid4().hex[:8]}"
        branch_response = await client.post(
            f"{GITHUB_API}/repos/{repository}/git/refs",
            json={"ref": f"refs/heads/{branch}", "sha": expected_head_sha},
        )
        branch_response.raise_for_status()
        update_response = await client.put(
            f"{GITHUB_API}/repos/{repository}/contents/{encoded_path}",
            json={
                "message": f"DevPilot AI: propose fix for PR #{pr_number}",
                "content": base64.b64encode(updated_text.encode("utf-8")).decode("ascii"),
                "sha": content_payload.get("sha"),
                "branch": branch,
            },
        )
        update_response.raise_for_status()
        base_branch = pr.get("base", {}).get("ref")
        followup = await client.post(
            f"{GITHUB_API}/repos/{repository}/pulls",
            json={
                "title": f"DevPilot AI proposed fix for PR #{pr_number}",
                "head": branch,
                "base": base_branch,
                "body": (
                    f"This follow-up pull request contains a single-file patch proposed by DevPilot AI for #{pr_number}.\n\n"
                    "The patch was explicitly requested by a repository administrator. It has not been tested or independently verified. "
                    "Please inspect the diff and run the project's tests before merging. DevPilot did not approve or merge this pull request."
                ),
                "maintainer_can_modify": False,
            },
        )
        followup.raise_for_status()
        created_pr = followup.json()
        return {
            "applied": True,
            "branch": branch,
            "commit_sha": update_response.json().get("commit", {}).get("sha"),
            "pull_request_url": created_pr.get("html_url"),
            "pull_request_number": created_pr.get("number"),
            "status": "fix_branch_and_review_pr_created",
            "tests_executed": False,
            "requires_human_review": True,
        }
