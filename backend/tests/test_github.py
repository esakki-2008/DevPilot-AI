import pytest
from app.services.github import parse_github_url

def test_parse_github_repository_url():
    assert parse_github_url("https://github.com/owner/project") == ("owner", "project")

def test_parse_git_suffix():
    assert parse_github_url("https://github.com/owner/project.git") == ("owner", "project")

def test_reject_non_github_host():
    with pytest.raises(ValueError): parse_github_url("https://example.com/owner/project")

def test_reject_missing_repository():
    with pytest.raises(ValueError): parse_github_url("https://github.com/owner")
