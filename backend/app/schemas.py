from pydantic import BaseModel, Field, HttpUrl

class RepositoryInspectRequest(BaseModel):
    url: HttpUrl

class Finding(BaseModel):
    severity: str
    title: str
    detail: str
    file: str
    line: int | None = None

class AssistantRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1200)
    code: str = Field(default="", max_length=16000)

class CodeChangeRequest(BaseModel):
    task: str = Field(min_length=5, max_length=1200)
    file_path: str = Field(min_length=1, max_length=240)
    code: str = Field(min_length=1, max_length=16000)

class RepositoryFileRequest(BaseModel):
    url: HttpUrl
    path: str = Field(min_length=1, max_length=500)
    ref: str | None = Field(default=None, max_length=200)

class RepositoryAnalyzeRequest(BaseModel):
    url: HttpUrl
    ref: str | None = Field(default=None, max_length=200)

class PullRequestReviewRequest(BaseModel):
    repository_url: HttpUrl
    pr_number: int = Field(ge=1, le=2_147_483_647)

class ApplyFixRequest(BaseModel):
    repository_url: HttpUrl
    pr_number: int = Field(ge=1, le=2_147_483_647)
    expected_head_sha: str = Field(min_length=40, max_length=40, pattern=r"^[0-9a-fA-F]{40}$")
    fix_diff: str = Field(min_length=1, max_length=12000)
