"""Map SNO's ranked feed directly to DTH article summaries."""

from datetime import UTC

from dth_data.models import ArticleSummary, Author, Image, ImageVariant
from dth_data.models.trending import TrendingResult
from dth_data.utils.html import html_to_text

from ..schemas.trending import (
    SNOTrendingArticle,
    SNOTrendingAuthor,
    SNOTrendingImage,
    SNOTrendingResponse,
)


def _parse_author(author: SNOTrendingAuthor) -> Author:
    return Author(
        name=author.name.strip(),
        id=str(author.id) if author.id is not None else None,
        job_title=author.title,
        profile_url=author.url,
    )


def _parse_image(image: SNOTrendingImage) -> Image:
    variants = [
        ImageVariant(
            url=size.url,
            width=size.width,
            height=size.height,
        )
        for size in image.sizes.values()
        if size.url != image.url
    ]

    variants.sort(key=lambda variant: variant.width)

    credits = [
        p.name.strip()
        for p in image.photographers
        if p.name.strip()
    ]

    # Only the variants have dimensions in the trending response.
    return Image(
        url=image.url,
        alt=image.alt,
        caption=html_to_text(image.caption),
        credit=", ".join(credits) or None,
        variants=variants,
    )


def parse_trending_article_summary(
    story: SNOTrendingArticle,
) -> ArticleSummary:
    return ArticleSummary(
        id=str(story.id),
        title=html_to_text(story.title) or "",
        subtitle=html_to_text(story.deck),
        excerpt=html_to_text(story.excerpt),
        url=story.url,
        source="dailytarheel",
        published_at=story.date.astimezone(UTC),
        authors=[
            _parse_author(author)
            for author in story.authors
        ],
        featured_image=(
            _parse_image(story.image)
            if story.image else None
        ),
    )


def parse_trending_result(
    data: SNOTrendingResponse,
) -> TrendingResult:
    """Preserve SNO's ranking order and feed generation time."""

    return TrendingResult(
        generated_at=data.generated_at.astimezone(UTC),
        view_days=data.view_days,
        published_days=data.published_days,
        articles=[
            parse_trending_article_summary(story)
            for story in data.stories
        ],
    )