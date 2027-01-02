from pydantic import AwareDatetime, BaseModel

from dth_data.models.article import ArticleSummary


class TrendingResult(BaseModel):
    generated_at: AwareDatetime
    view_days: int
    published_days: int
    articles: list[ArticleSummary]