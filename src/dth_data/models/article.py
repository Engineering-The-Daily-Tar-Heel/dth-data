from pydantic import AwareDatetime, BaseModel, Field

from .author import Author
from .image import Image


class ArticleSummary(BaseModel):
    id: str
    title: str
    url: str
    source: str
    published_at: AwareDatetime
    authors: list[Author]

    subtitle: str | None = None
    excerpt: str | None = None
    featured_image: Image | None = None


class Article(ArticleSummary):
    slug: str
    content_html: str
    updated_at: AwareDatetime

    kicker: str | None = None
    dateline: str | None = None
    categories: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)