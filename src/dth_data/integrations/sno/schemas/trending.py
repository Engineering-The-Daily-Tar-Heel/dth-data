from pydantic import AwareDatetime, BaseModel, Field


class SNOTrendingAuthor(BaseModel):
    id: int | None = None
    name: str
    url: str | None = None
    title: str | None = None


class SNOTrendingImageSize(BaseModel):
    url: str
    width: int
    height: int


class SNOTrendingImage(BaseModel):
    id: int
    url: str
    alt: str | None = None
    caption: str | None = None
    photographers: list[SNOTrendingAuthor] = Field(
        default_factory=list
    )
    sizes: dict[str, SNOTrendingImageSize] = Field(
        default_factory=dict
    )


class SNOTrendingArticle(BaseModel):
    id: int
    title: str
    deck: str | None = None
    url: str
    excerpt: str | None = None
    date: AwareDatetime
    authors: list[SNOTrendingAuthor] = Field(
        default_factory=list
    )
    image: SNOTrendingImage | None = None
    rank: int


class SNOTrendingResponse(BaseModel):
    generated_at: AwareDatetime
    view_days: int
    published_days: int
    count: int
    stories: list[SNOTrendingArticle]