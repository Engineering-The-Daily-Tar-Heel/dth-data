import pytest
from pydantic import ValidationError

from dth_data.integrations.sno.schemas.trending import SNOTrendingResponse


def test_nested_fields_and_defaults(trending_response):
    assert trending_response.count == 2
    first, second = trending_response.stories
    assert (first.id, first.rank) == (42, 1)
    assert first.image.sizes["small"].width == 600
    assert first.authors[1].id is None
    assert second.image is None
    assert second.authors == []
    assert second.deck is second.excerpt is None


def test_no_optional_image_metadata(trending_raw):
    image = trending_raw["stories"][0]["image"]
    del image["sizes"], image["photographers"]
    parsed = SNOTrendingResponse.model_validate(trending_raw).stories[0].image
    assert parsed.sizes == {}
    assert parsed.photographers == []


@pytest.mark.parametrize("key", ["generated_at", "view_days", "published_days", "count", "stories"])
def test_missing_response_field(trending_raw, key):
    del trending_raw[key]
    with pytest.raises(ValidationError) as error:
        SNOTrendingResponse.model_validate(trending_raw)
    assert error.value.errors()[0]["loc"] == (key,)


@pytest.mark.parametrize("key", ["id", "rank", "url", "date", "title"])
def test_missing_story_field(trending_raw, key):
    del trending_raw["stories"][1][key]
    with pytest.raises(ValidationError) as error:
        SNOTrendingResponse.model_validate(trending_raw)
    assert error.value.errors()[0]["loc"] == ("stories", 1, key)


@pytest.mark.parametrize("field", ["generated_at", "date"])
@pytest.mark.parametrize("value", ["invalid", "2027-01-02T00:30:00"])
def test_requires_aware_timestamps(trending_raw, field, value):
    target = trending_raw if field == "generated_at" else trending_raw["stories"][0]
    target[field] = value
    with pytest.raises(ValidationError) as error:
        SNOTrendingResponse.model_validate(trending_raw)
    assert error.value.errors()[0]["loc"][-1] == field


def test_ignores_unmodeled_fields(trending_raw):
    trending_raw["internal"] = "private"
    parsed = SNOTrendingResponse.model_validate(trending_raw).model_dump()
    assert "internal" not in parsed
    for story in parsed["stories"]:
        assert "views" not in story
        assert "comments" not in story
