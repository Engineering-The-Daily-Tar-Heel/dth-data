from pydantic import BaseModel


class Author(BaseModel):
    name: str
    id: str | None = None
    job_title: str | None = None
    profile_url: str | None = None