from pydantic import BaseModel, HttpUrl

class RepositoryInspectRequest(BaseModel):
    url: HttpUrl

class Finding(BaseModel):
    severity: str
    title: str
    detail: str
    file: str
    line: int | None = None
