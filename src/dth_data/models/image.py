from pydantic import BaseModel, Field


class ImageVariant(BaseModel):
    url: str
    width: int
    height: int


class Image(BaseModel):
    url: str
    alt: str | None = None
    caption: str | None = None
    credit: str | None = None
    width: int | None = None
    height: int | None = None
    variants: list[ImageVariant] = Field(default_factory=list)