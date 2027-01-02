import pytest
from pydantic import ValidationError

from dth_data.integrations.sno.schemas.articles import SNOArticle


@pytest.mark.parametrize(
    "field",
    [
        "id",
        "title",
        "content",
        "excerpt",
        "slug",
        "link",
        "status",
        "date_gmt",
        "modified_gmt",
    ],
)
def test_missing_required_field(
    sno_article_raw: dict,
    field: str,
) -> None:
    del sno_article_raw[field]

    with pytest.raises(ValidationError) as exc_info:
        SNOArticle.model_validate(sno_article_raw)

    errors = exc_info.value.errors()

    assert len(errors) == 1
    assert errors[0]["loc"] == (field,)
    assert errors[0]["type"] == "missing"

@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", "invalid"),
        ("title", 123),
        ("content", []),
        ("meta", "invalid"),
        ("date_gmt", "not-a-date"),
        ("_embedded", 123),
    ],
)
def test_invalid_field_type(
    sno_article_raw: dict,
    field: str,
    value: object,
) -> None:
    sno_article_raw[field] = value

    with pytest.raises(ValidationError) as exc_info:
        SNOArticle.model_validate(sno_article_raw)

    errors = exc_info.value.errors()

    assert len(errors) == 1
    assert errors[0]["loc"] == (field,)

def test_missing_metadata(sno_article_raw: dict) -> None:
    sno_article_raw.pop("meta", None)

    article = SNOArticle.model_validate(sno_article_raw)

    assert article.meta.writer == []
    assert article.meta.jobtitle is None
    assert article.meta.sno_deck is None


def test_missing_embedded(sno_article_raw: dict) -> None:
    sno_article_raw.pop("_embedded", None)

    article = SNOArticle.model_validate(sno_article_raw)

    assert article.embedded.featured_media == []
    assert article.embedded.terms == []

def test_unexpected_fields_ignored(sno_article_raw: dict) -> None:
    sno_article_raw["unexpected_field"] = "some value"

    article = SNOArticle.model_validate(sno_article_raw)

    assert "unexpected_field" not in article.model_dump()


        
def test_valid_article(sno_article_raw: dict) -> None:
    article = SNOArticle.model_validate(sno_article_raw)

    assert article.id == 494871
    assert article.meta.writer == ["Colby Cotrone"]
    assert article.embedded.featured_media[0].media_details.height == 1200
    assert article.embedded.featured_media[0].media_details.width == 1800