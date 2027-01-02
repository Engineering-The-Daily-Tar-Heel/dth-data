from datetime import UTC, datetime, timedelta

from dth_data.integrations.sno.parsers.trending import (
    parse_trending_article_summary,
    parse_trending_result,
)
from dth_data.models import ArticleSummary
from dth_data.models.trending import TrendingResult


def test_result_preserves_window_and_rank_order(trending_response):
    result = parse_trending_result(trending_response)
    assert isinstance(result, TrendingResult)
    assert (result.view_days, result.published_days) == (7, 30)
    assert result.generated_at == datetime(2027, 1, 2, 5, 30, tzinfo=UTC)
    assert result.generated_at.utcoffset() == timedelta(0)
    assert [story.id for story in result.articles] == ["42", "87"]
    assert all(type(story) is ArticleSummary for story in result.articles)


def test_article_fields(trending_response):
    article = parse_trending_article_summary(trending_response.stories[0])
    assert article.title == "Arts & culture"
    assert article.subtitle == "Weekend guide"
    assert article.excerpt == "Music & dance"
    assert article.url == "https://example.org/42/"
    assert article.source == "dailytarheel"
    assert article.published_at == datetime(2026, 12, 27, 0, 45, tzinfo=UTC)
    assert article.published_at.utcoffset() == timedelta(0)


def test_authors_and_attribution(trending_response):
    first, second = parse_trending_result(trending_response).articles[0].authors
    assert (first.name, first.id) == ("Avery Lane", "9")
    assert first.profile_url == "https://example.org/avery/"
    assert first.job_title == "Staff Writer"
    assert second.name == "Sam Lee"
    assert second.id is second.profile_url is second.job_title is None


def test_image_metadata_and_variants(trending_response):
    image = parse_trending_result(trending_response).articles[0].featured_image
    assert image.url == "https://example.org/full.jpg"
    assert image.alt == "A stage"
    assert image.caption == "Opening night"
    assert image.credit == "Pat Hill, Max Park"
    assert image.width is image.height is None
    assert [(v.url, v.width, v.height) for v in image.variants] == [
        ("https://example.org/sm.jpg", 600, 400),
        ("https://example.org/lg.jpg", 1200, 800),
    ]


def test_image_without_credit_or_sizes(trending_response):
    image = trending_response.stories[0].image
    image.photographers.clear()
    image.sizes.clear()
    parsed = parse_trending_result(trending_response).articles[0].featured_image
    assert parsed.credit is None
    assert parsed.variants == []


def test_minimal_story(trending_response):
    article = parse_trending_result(trending_response).articles[1]
    assert article.featured_image is None
    assert article.authors == []
    assert article.subtitle is article.excerpt is None


def test_empty_feed(trending_response):
    trending_response.count = 0
    trending_response.stories.clear()
    assert parse_trending_result(trending_response).articles == []


def test_public_serialization(trending_response):
    data = parse_trending_result(trending_response).model_dump(mode="json")
    assert set(data) == {"generated_at", "view_days", "published_days", "articles"}
    for article in data["articles"]:
        assert set(article) == set(ArticleSummary.model_fields)
        assert {"rank", "views", "comments", "content_html"}.isdisjoint(article)
