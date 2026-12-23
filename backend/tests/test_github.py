import pytest
from app.services.github import parse_github_url, validate_repo_path

def test_parse_github_repository_url():
    assert parse_github_url("https://github.com/owner/project") == ("owner", "project")

def test_parse_git_suffix():
    assert parse_github_url("https://github.com/owner/project.git") == ("owner", "project")

def test_reject_non_github_host():
    with pytest.raises(ValueError): parse_github_url("https://example.com/owner/project")

def test_reject_missing_repository():
    with pytest.raises(ValueError): parse_github_url("https://github.com/owner")

@pytest.mark.parametrize("path", ["../secrets.txt", "/etc/passwd", "src/../../secret.py", "%252e%252e/secret.py", "src\\\\secret.py", ""])
def test_reject_unsafe_repository_paths(path):
    with pytest.raises(ValueError): validate_repo_path(path)

def test_accept_supported_relative_source_path():
    assert validate_repo_path("backend/app/main.py") == "backend/app/main.py"

def test_reject_unsupported_file_type():
    with pytest.raises(ValueError): validate_repo_path("assets/logo.png")
