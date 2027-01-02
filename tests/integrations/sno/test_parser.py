from datetime import UTC, datetime, timedelta, timezone

import pytest

from dth_data.integrations.sno.parsers.articles import (
    _parse_authors,
    _parse_datetime,
    _parse_image,
    _parse_terms,
    parse_article,
    parse_article_summary,
)
from dth_data.integrations.sno.schemas.articles import (
    RenderedField,
    SNOArticle,
    SNOFeaturedMedia,
    SNOImageMetadata,
    SNOImageSize,
    SNOMediaDetails,
    SNOMetadata,
    SNOTerm,
)
from dth_data.models import Article, ArticleSummary, Author, Image

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def sample_terms() -> list[list[SNOTerm]]:
    return [
        [
            SNOTerm(
                id=1,
                name="Sports",
                slug="sports",
                taxonomy="category",
            ),
            SNOTerm(
                id=2,
                name="Basketball",
                slug="basketball",
                taxonomy="category",
            ),
        ],
        [
            SNOTerm(
                id=3,
                name="UNC",
                slug="unc",
                taxonomy="post_tag",
            ),
        ],
        [
            SNOTerm(
                id=4,
                name="Jane Smith",
                slug="jane-smith",
                taxonomy="staff_name",
                link="https://example.com/staff/jane-smith",
            ),
            SNOTerm(
                id=5,
                name="John Doe",
                slug="john-doe",
                taxonomy="staff_name",
                link="https://example.com/staff/john-doe",
            ),
        ],
    ]


@pytest.fixture
def sample_media() -> SNOFeaturedMedia:
    return SNOFeaturedMedia(
        source_url="https://example.com/image.jpg",
        alt_text="UNC basketball game",
        caption=RenderedField(
            rendered="<p>UNC defeats <strong>Duke</strong>.</p>"
        ),
        media_details=SNOMediaDetails(
            width=1800,
            height=1200,
            image_meta=SNOImageMetadata(
                credit="Jane Smith",
            ),
            sizes={
                "large": SNOImageSize(
                    source_url="https://example.com/large.jpg",
                    width=1200,
                    height=800,
                ),
                "thumbnail": SNOImageSize(
                    source_url="https://example.com/thumbnail.jpg",
                    width=150,
                    height=150,
                ),
                "medium": SNOImageSize(
                    source_url="https://example.com/medium.jpg",
                    width=600,
                    height=400,
                ),
                "full": SNOImageSize(
                    source_url="https://example.com/image.jpg",
                    width=1800,
                    height=1200,
                ),
            },
        ),
    )


# ============================================================================
# _parse_terms
# ============================================================================


@pytest.mark.parametrize(
    ("taxonomy", "expected"),
    [
        ("category", ["Sports", "Basketball"]),
        ("post_tag", ["UNC"]),
        ("staff_name", ["Jane Smith", "John Doe"]),
        ("unknown", []),
    ],
)
def test_parse_terms(
    sample_terms: list[list[SNOTerm]],
    taxonomy: str,
    expected: list[str],
) -> None:
    result = _parse_terms(sample_terms, taxonomy)

    assert result == expected


@pytest.mark.parametrize(
    "terms",
    [
        [],
        [[]],
        [[], [], []],
    ],
)
def test_parse_terms_empty(
    terms: list[list[SNOTerm]],
) -> None:
    assert _parse_terms(terms, "category") == []


def test_parse_terms_independent_of_group_order(
    sample_terms: list[list[SNOTerm]],
) -> None:
    sample_terms.reverse()

    result = _parse_terms(sample_terms, "category")

    assert result == ["Sports", "Basketball"]


# ============================================================================
# _parse_authors
# ============================================================================


def test_parse_single_author(
    sample_terms: list[list[SNOTerm]],
) -> None:
    meta = SNOMetadata(
        writer=["Jane Smith"],
        jobtitle="Senior Writer",
    )

    authors = _parse_authors(meta, sample_terms)

    assert len(authors) == 1
    assert authors[0] == Author(
        name="Jane Smith",
        id="4",
        job_title="Senior Writer",
        profile_url="https://example.com/staff/jane-smith",
    )


def test_parse_multiple_authors(
    sample_terms: list[list[SNOTerm]],
) -> None:
    meta = SNOMetadata(
        writer=["Jane Smith", "John Doe"],
        jobtitle="Senior Writer",
    )

    authors = _parse_authors(meta, sample_terms)

    assert len(authors) == 2
    assert authors[0].name == "Jane Smith"
    assert authors[0].id == "4"
    assert authors[1].name == "John Doe"
    assert authors[1].id == "5"

    assert all(author.job_title is None for author in authors)


def test_parse_authors_preserves_writer_order(
    sample_terms: list[list[SNOTerm]],
) -> None:
    meta = SNOMetadata(
        writer=["John Doe", "Jane Smith"],
    )

    authors = _parse_authors(meta, sample_terms)

    assert [author.name for author in authors] == [
        "John Doe",
        "Jane Smith",
    ]


def test_parse_author_without_staff_profile(
    sample_terms: list[list[SNOTerm]],
) -> None:
    meta = SNOMetadata(
        writer=["Guest Writer"],
        jobtitle="Guest Contributor",
    )

    authors = _parse_authors(meta, sample_terms)

    assert authors == [
        Author(
            name="Guest Writer",
            job_title="Guest Contributor",
        )
    ]


def test_parse_mixed_staff_and_guest_authors(
    sample_terms: list[list[SNOTerm]],
) -> None:
    meta = SNOMetadata(
        writer=["Jane Smith", "Guest Writer"],
    )

    authors = _parse_authors(meta, sample_terms)

    assert len(authors) == 2
    assert authors[0].id == "4"
    assert authors[1].name == "Guest Writer"
    assert authors[1].id is None
    assert authors[1].profile_url is None


def test_parse_authors_without_metadata(
    sample_terms: list[list[SNOTerm]],
) -> None:
    meta = SNOMetadata()

    authors = _parse_authors(meta, sample_terms)

    assert authors == []


def test_parse_authors_without_terms() -> None:
    meta = SNOMetadata(writer=["Jane Smith"])

    authors = _parse_authors(meta, [])

    assert authors == [Author(name="Jane Smith")]


def test_parse_authors_without_job_title(
    sample_terms: list[list[SNOTerm]],
) -> None:
    meta = SNOMetadata(writer=["Jane Smith"])

    authors = _parse_authors(meta, sample_terms)

    assert authors[0].job_title is None


# ============================================================================
# _parse_image
# ============================================================================


def test_parse_image(sample_media: SNOFeaturedMedia) -> None:
    image = _parse_image(sample_media)

    assert isinstance(image, Image)
    assert image.url == "https://example.com/image.jpg"
    assert image.width == 1800
    assert image.height == 1200
    assert image.alt == "UNC basketball game"
    assert image.credit == "Jane Smith"


def test_parse_image_variants(
    sample_media: SNOFeaturedMedia,
) -> None:
    image = _parse_image(sample_media)

    assert len(image.variants) == 3

    assert [
        (variant.url, variant.width, variant.height)
        for variant in image.variants
    ] == [
        ("https://example.com/thumbnail.jpg", 150, 150),
        ("https://example.com/medium.jpg", 600, 400),
        ("https://example.com/large.jpg", 1200, 800),
    ]


def test_parse_image_variants_sorted(
    sample_media: SNOFeaturedMedia,
) -> None:
    image = _parse_image(sample_media)

    widths = [variant.width for variant in image.variants]

    assert widths == sorted(widths)


def test_parse_image_excludes_original_variant(
    sample_media: SNOFeaturedMedia,
) -> None:
    image = _parse_image(sample_media)

    assert all(
        variant.url != image.url
        for variant in image.variants
    )


def test_parse_image_without_media_details() -> None:
    media = SNOFeaturedMedia(
        source_url="https://example.com/image.jpg",
    )

    image = _parse_image(media)

    assert image.url == "https://example.com/image.jpg"
    assert image.width is None
    assert image.height is None
    assert image.credit is None
    assert image.caption is None
    assert image.alt is None
    assert image.variants == []


def test_parse_image_without_image_metadata() -> None:
    media = SNOFeaturedMedia(
        source_url="https://example.com/image.jpg",
        media_details=SNOMediaDetails(
            width=1200,
            height=800,
        ),
    )

    image = _parse_image(media)

    assert image.width == 1200
    assert image.height == 800
    assert image.credit is None
    assert image.variants == []


def test_parse_image_empty_metadata() -> None:
    media = SNOFeaturedMedia(
        source_url="https://example.com/image.jpg",
        alt_text="",
        caption=RenderedField(rendered=""),
        media_details=SNOMediaDetails(
            image_meta=SNOImageMetadata(credit=""),
        ),
    )

    image = _parse_image(media)

    assert image.alt == ""
    assert image.caption is None
    assert image.credit is None


def test_parse_image_caption_html(
    sample_media: SNOFeaturedMedia,
) -> None:
    image = _parse_image(sample_media)

    assert image.caption is not None
    assert "<p>" not in image.caption
    assert "<strong>" not in image.caption
    assert "UNC defeats" in image.caption
    assert "Duke" in image.caption


# ============================================================================
# _parse_datetime
# ============================================================================


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (
            datetime(2026, 12, 23, 21, 0, 10),
            datetime(2026, 12, 23, 21, 0, 10, tzinfo=UTC),
        ),
        (
            datetime(2026, 12, 23, 21, 0, 10, tzinfo=UTC),
            datetime(2026, 12, 23, 21, 0, 10, tzinfo=UTC),
        ),
        (
            datetime(
                2026, 12, 23, 16, 0, 10,
                tzinfo=timezone(timedelta(hours=-5)),
            ),
            datetime(2026, 12, 23, 21, 0, 10, tzinfo=UTC),
        ),
        (
            datetime(
                2026, 12, 24, 2, 30, 10,
                tzinfo=timezone(timedelta(hours=5, minutes=30)),
            ),
            datetime(2026, 12, 23, 21, 0, 10, tzinfo=UTC),
        ),
    ],
    ids=[
        "naive_datetime",
        "utc_datetime",
        "negative_offset",
        "positive_offset_day_boundary",
    ],
)
def test_parse_datetime(
    value: datetime,
    expected: datetime,
) -> None:
    result = _parse_datetime(value)

    assert result == expected
    assert result.tzinfo is UTC


# ============================================================================
# parse_article_summary
# ============================================================================


def test_parse_article_summary(sno_article: SNOArticle) -> None:
    summary = parse_article_summary(sno_article)

    assert type(summary) is ArticleSummary
    assert summary.id == "494871"
    assert summary.title == (
        "Three UNC men’s soccer athletes selected "
        "in MLS SuperDraft 2027"
    )
    assert summary.source == "dailytarheel"
    assert summary.url == sno_article.link
    assert summary.published_at == datetime(
        2026, 12, 23, 21, 0, 10, tzinfo=UTC
    )


def test_article_summary_authors(
    sno_article: SNOArticle,
) -> None:
    summary = parse_article_summary(sno_article)

    assert len(summary.authors) == 1
    assert summary.authors[0].name == "Colby Cotrone"
    assert summary.authors[0].id == "17606"
    assert summary.authors[0].job_title == "Senior Writer"


def test_article_summary_featured_image(
    sno_article: SNOArticle,
) -> None:
    summary = parse_article_summary(sno_article)

    assert summary.featured_image is not None
    assert summary.featured_image.width == 1800
    assert summary.featured_image.height == 1200
    assert len(summary.featured_image.variants) == 7


def test_article_summary_without_featured_image(
    sno_article: SNOArticle,
) -> None:
    sno_article.embedded.featured_media = []

    summary = parse_article_summary(sno_article)

    assert summary.featured_image is None


def test_article_summary_excludes_full_content(
    sno_article: SNOArticle,
) -> None:
    summary = parse_article_summary(sno_article)
    data = summary.model_dump()

    excluded_fields = {
        "content_html",
        "updated_at",
        "slug",
        "categories",
        "tags",
        "kicker",
        "dateline",
    }

    assert excluded_fields.isdisjoint(data)


def test_article_summary_plain_text(
    sno_article: SNOArticle,
) -> None:
    sno_article.title.rendered = "<strong>UNC Basketball</strong>"
    sno_article.meta.sno_deck = "<p>Season preview</p>"
    sno_article.excerpt.rendered = "<p>UNC &amp; Duke</p>"

    summary = parse_article_summary(sno_article)

    assert summary.title == "UNC Basketball"
    assert summary.subtitle == "Season preview"
    assert summary.excerpt == "UNC & Duke"


def test_article_summary_without_metadata(
    sno_article: SNOArticle,
) -> None:
    sno_article.meta = SNOMetadata()

    summary = parse_article_summary(sno_article)

    assert summary.authors == []
    assert summary.subtitle is None


# ============================================================================
# parse_article
# ============================================================================


def test_parse_article(sno_article: SNOArticle) -> None:
    article = parse_article(sno_article)

    assert isinstance(article, Article)
    assert isinstance(article, ArticleSummary)
    assert article.id == "494871"
    assert article.slug == "sports-mens-soccer-mls-draft-brief-dec-2026"
    assert article.source == "dailytarheel"
    assert article.categories == ["Men's Soccer", "Sports"]
    assert article.tags == []
    assert article.updated_at == datetime(
        2026, 12, 23, 21, 0, 10, tzinfo=UTC
    )


def test_article_inherits_summary_fields(
    sno_article: SNOArticle,
) -> None:
    summary = parse_article_summary(sno_article)
    article = parse_article(sno_article)

    summary_data = summary.model_dump()
    article_data = article.model_dump()

    for field, value in summary_data.items():
        assert article_data[field] == value


def test_article_content_sanitization(
    sno_article: SNOArticle,
) -> None:
    sno_article.content.rendered = (
        '<p class="wordpress" style="color: red;">'
        'UNC defeated <strong>Duke</strong>.'
        '</p>'
        '<style>p { color: red; }</style>'
    )

    article = parse_article(sno_article)

    assert article.content_html == (
        "<p>UNC defeated <strong>Duke</strong>.</p>"
    )


def test_article_optional_fields(
    sno_article: SNOArticle,
) -> None:
    sno_article.meta.kicker = ""
    sno_article.meta.dateline = ""

    article = parse_article(sno_article)

    assert article.kicker is None
    assert article.dateline is None


def test_article_populated_optional_fields(
    sno_article: SNOArticle,
) -> None:
    sno_article.meta.kicker = "<strong>Breaking News</strong>"
    sno_article.meta.dateline = "<p>CHAPEL HILL</p>"

    article = parse_article(sno_article)

    assert article.kicker == "Breaking News"
    assert article.dateline == "CHAPEL HILL"


def test_article_without_terms(
    sno_article: SNOArticle,
) -> None:
    sno_article.embedded.terms = []

    article = parse_article(sno_article)

    assert article.categories == []
    assert article.tags == []

    # Preserve the editorial byline without a matching staff profile.
    assert len(article.authors) == 1
    assert article.authors[0].name == "Colby Cotrone"
    assert article.authors[0].id is None


def test_article_serialization(
    sno_article: SNOArticle,
) -> None:
    article = parse_article(sno_article)

    serialized = article.model_dump_json()
    restored = Article.model_validate_json(serialized)

    assert restored == article


def test_article_parser_does_not_mutate_input(
    sno_article: SNOArticle,
) -> None:
    original = sno_article.model_copy(deep=True)

    parse_article(sno_article)

    assert sno_article == original


def test_article_parser_is_deterministic(
    sno_article: SNOArticle,
) -> None:
    first = parse_article(sno_article)
    second = parse_article(sno_article)

    assert first == second