import pytest

from dth_data.integrations.sno.urls import extract_article_id


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://dailytarheel.com/494871/", 494871),
        ("https://dailytarheel.com/494871", 494871),
        ("http://dailytarheel.com/494871/", 494871),
        ("https://www.dailytarheel.com/494871/", 494871),
        ("https://dailytarheel.com/494871/sports/example/", 494871),
        ("https://dailytarheel.com/494871/?utm_source=instagram", 494871),
        ("https://dailytarheel.com/494871/#comments", 494871),
        ("  https://dailytarheel.com/494871/  ", 494871),
        ("https://dailytarheel.com/1/", 1),
    ],
)
def test_extract_article_id(url, expected):
    assert extract_article_id(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/494871/",
        "https://dailytarheel.com.example.com/494871/",
        "https://fake-dailytarheel.com/494871/",
        "https://sports.dailytarheel.com/494871/",
    ],
)
def test_invalid_domain(url):
    with pytest.raises(ValueError, match="must belong"):
        extract_article_id(url)


@pytest.mark.parametrize(
    "url",
    [
        "ftp://dailytarheel.com/494871/",
        "file:///494871/",
        "dailytarheel.com/494871/",
        "",
        "not a url",
    ],
)
def test_invalid_scheme(url):
    with pytest.raises(ValueError, match="HTTP or HTTPS"):
        extract_article_id(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://dailytarheel.com/",
        "https://dailytarheel.com/category/sports/",
        "https://dailytarheel.com/author/example/",
        "https://dailytarheel.com/abc/",
        "https://dailytarheel.com/123abc/",
        "https://dailytarheel.com/-123/",
        "https://dailytarheel.com/12.5/",
        "https://dailytarheel.com/１２３/",
        "https://dailytarheel.com/?p=494871",
    ],
)
def test_invalid_article_path(url):
    with pytest.raises(ValueError, match="Could not extract"):
        extract_article_id(url)


def test_zero_article_id():
    with pytest.raises(ValueError, match="positive"):
        extract_article_id("https://dailytarheel.com/0/")