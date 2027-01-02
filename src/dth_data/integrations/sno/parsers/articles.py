from datetime import UTC, datetime

from dth_data.models import (
    Article,
    ArticleSummary,
    Author,
    Image,
    ImageVariant,
)
from dth_data.utils.html import html_to_text, sanitize_html

from ..schemas.articles import (
    SNOArticle,
    SNOFeaturedMedia,
    SNOMetadata,
    SNOTerm,
)


def _parse_terms(
    terms: list[list[SNOTerm]],
    taxonomy: str,
) -> list[str]:
    result = []

    for group in terms:
        for term in group:
            if term.taxonomy == taxonomy:
                result.append(term.name)

    return result

def _parse_authors(
    meta: SNOMetadata,
    terms: list[list[SNOTerm]],
) -> list[Author]:
    staff_lookup = {
        term.name: term
        for group in terms
        for term in group
        if term.taxonomy == "staff_name"
    }

    authors = []

    for name in meta.writer:
        staff = staff_lookup.get(name)

        author = Author(
            name=name,
            id=str(staff.id) if staff else None,
            profile_url=staff.link if staff else None,
            job_title=meta.jobtitle if len(meta.writer) == 1 else None,
        )

        authors.append(author)

    return authors

def _parse_image(media: SNOFeaturedMedia) -> Image:
    details = media.media_details

    variants = []

    if details:
        variants = [
            ImageVariant(
                url=size.source_url,
                width=size.width,
                height=size.height,
            )
            for size in details.sizes.values()
            if size.source_url != media.source_url
        ]
        variants.sort(key=lambda variant: variant.width)

    return Image(
        url=media.source_url,
        alt=media.alt_text,
        caption=html_to_text(
            media.caption.rendered if media.caption else None
        ),
        credit=(
            details.image_meta.credit or None
            if details and details.image_meta
            else None
        ),
        width=details.width if details else None,
        height=details.height if details else None,
        variants=variants,
    )

def _parse_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)

def parse_article_summary(data: SNOArticle) -> ArticleSummary:
    media = data.embedded.featured_media

    return ArticleSummary(
        id=str(data.id),
        title=html_to_text(data.title.rendered) or "",
        subtitle=html_to_text(data.meta.sno_deck),
        excerpt=html_to_text(data.excerpt.rendered),
        url=data.link,
        source="dailytarheel",
        published_at=_parse_datetime(data.date_gmt),
        authors=_parse_authors(data.meta, data.embedded.terms),
        featured_image=_parse_image(media[0]) if media else None,
    )

def parse_article(data: SNOArticle) -> Article:
    summary = parse_article_summary(data)

    return Article(
        **summary.model_dump(),
        slug=data.slug,
        content_html=sanitize_html(data.content.rendered),
        updated_at=_parse_datetime(data.modified_gmt),
        kicker=html_to_text(data.meta.kicker),
        dateline=html_to_text(data.meta.dateline),
        categories=_parse_terms(
            data.embedded.terms, "category"
        ),
        tags=_parse_terms(
            data.embedded.terms, "post_tag"
        ),
    )
