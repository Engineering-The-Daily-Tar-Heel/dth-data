from datetime import datetime

from pydantic import BaseModel, Field


class RenderedField(BaseModel):
    rendered: str
    protected: bool | None = None

class SNOMetadata(BaseModel):
    writer: list[str] = Field(default_factory=list)
    jobtitle: str | None = None
    sno_deck: str | None = None
    kicker: str | None = None
    dateline: str | None = None

class SNOImageSize(BaseModel):
    source_url: str
    width: int
    height: int

class SNOImageMetadata(BaseModel):
    credit: str | None = None

class SNOMediaDetails(BaseModel):
    width: int | None = None
    height: int | None = None
    sizes: dict[str, SNOImageSize] = Field(default_factory=dict)
    image_meta: SNOImageMetadata | None = None

class SNOFeaturedMedia(BaseModel):
    source_url: str
    alt_text: str | None = None
    caption: RenderedField | None = None
    media_details: SNOMediaDetails | None = None


class SNOTerm(BaseModel):
    id: int
    name: str
    slug: str
    taxonomy: str
    link: str | None = None

class SNOEmbedded(BaseModel):
    featured_media: list[SNOFeaturedMedia] = Field(
        default_factory=list,
        alias="wp:featuredmedia",
    )

    terms: list[list[SNOTerm]] = Field(
        default_factory=list,
        alias="wp:term",
    )

class SNOArticle(BaseModel):
    id: int
    slug: str
    link: str
    status: str

    date_gmt: datetime
    modified_gmt: datetime

    title: RenderedField
    content: RenderedField
    excerpt: RenderedField

    meta: SNOMetadata = Field(default_factory=SNOMetadata)
    embedded: SNOEmbedded = Field(
        default_factory=SNOEmbedded,
        alias="_embedded",
    )