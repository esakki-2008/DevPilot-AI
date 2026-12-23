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
