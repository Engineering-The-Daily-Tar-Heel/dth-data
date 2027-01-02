import base64

import httpx
import pytest

from dth_data.exceptions import APIRequestError, APITimeoutError, InvalidResponseError
from dth_data.integrations.sno.client import SNOClient
from dth_data.models.trending import TrendingResult


def authenticated_client(handler):
    return SNOClient(
        username="test-user",
        application_password="fixture-only",
        transport=httpx.MockTransport(handler),
    )


def unexpected_request(request):
    pytest.fail("Invalid input reached the HTTP transport")


@pytest.mark.parametrize(
    ("username", "password"),
    [
        ("user", None), (None, "password"),
        ("", "password"), ("user", ""),
        ("  ", "password"), ("user", "  "),
    ],
)
def test_incomplete_credentials(username, password):
    with pytest.raises(ValueError):
        SNOClient(
            username=username,
            application_password=password,
            transport=httpx.MockTransport(unexpected_request),
        )


def test_missing_authentication():
    with SNOClient(transport=httpx.MockTransport(unexpected_request)) as client:
        with pytest.raises(ValueError):
            client.get_trending_article_summaries()


def test_default_request_and_public_result(trending_raw):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json=trending_raw)

    with authenticated_client(handler) as client:
        result = client.get_trending_article_summaries()

    assert len(requests) == 1
    request = requests[0]
    assert request.method == "GET"
    assert str(request.url).split("?")[0] == "https://dailytarheel.com/wp-json/sno/v1/trending"
    token = base64.b64encode(b"test-user:fixture-only").decode("ascii")
    assert request.headers["Authorization"] == f"Basic {token}"
    assert dict(request.url.params) == {
        "per_page": "10", "offset": "0", "view_days": "7", "published_days": "30",
        "include_children": "false", "exclude_missing_images": "false",
    }
    assert isinstance(result, TrendingResult)
    assert [a.id for a in result.articles] == ["42", "87"]
    assert "987654" not in result.model_dump_json()


def test_custom_parameters(trending_raw):
    def handler(request):
        assert dict(request.url.params) == {
            "per_page": "15", "offset": "10", "view_days": "90", "published_days": "0",
            "category": "sports", "tag": "football",
            "include_children": "true", "exclude_missing_images": "true",
        }
        return httpx.Response(200, json=trending_raw)

    trending_raw.update(view_days=90, published_days=0)
    with authenticated_client(handler) as client:
        result = client.get_trending_article_summaries(
            limit=15, offset=10, view_days=90, published_days=0,
            category="sports", tag="football",
            include_children=True, exclude_missing_images=True,
        )
    assert (result.view_days, result.published_days) == (90, 0)


@pytest.mark.parametrize("days", [1, 7, 14, 30, 90])
def test_valid_view_windows(trending_raw, days):
    def handler(request):
        assert request.url.params["view_days"] == str(days)
        assert request.url.params["per_page"] == "1"
        return httpx.Response(200, json=trending_raw)

    trending_raw.update(view_days=days, count=1, stories=trending_raw["stories"][:1])
    with authenticated_client(handler) as client:
        assert client.get_trending_article_summaries(limit=1, view_days=days).view_days == days


@pytest.mark.parametrize("days", [0, 7, 30, 90, 180, 365])
def test_valid_publication_windows(trending_raw, days):
    def handler(request):
        assert request.url.params["published_days"] == str(days)
        return httpx.Response(200, json=trending_raw)

    trending_raw.update(published_days=days)
    with authenticated_client(handler) as client:
        assert client.get_trending_article_summaries(published_days=days).published_days == days


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("limit", 0), ("limit", 16), ("offset", -1), ("offset", 11),
        ("view_days", 0), ("view_days", 2), ("view_days", 365),
        ("published_days", -1), ("published_days", 1), ("published_days", 14),
    ],
)
def test_bad_parameters_never_reach_sno(field, value):
    with authenticated_client(unexpected_request) as client:
        with pytest.raises(ValueError, match=field):
            client.get_trending_article_summaries(**{field: value})


def test_credentials_isolated_to_trending(trending_raw, sno_article_raw):
    seen = []

    def handler(request):
        path = request.url.path
        seen.append(path)
        if path == "/wp-json/sno/v1/trending":
            assert "authorization" in request.headers
            return httpx.Response(200, json=trending_raw)
        assert "authorization" not in request.headers
        if path == "/wp-json/wp/v2/posts":
            return httpx.Response(200, json=[sno_article_raw])
        return httpx.Response(200, json=sno_article_raw)

    article_id = sno_article_raw["id"]
    with authenticated_client(handler) as client:
        client.get_latest_article_summaries()
        client.get_trending_article_summaries()
        client.get_article(article_id)
        client.get_article_summaries([article_id])
    assert seen == [
        "/wp-json/wp/v2/posts", "/wp-json/sno/v1/trending",
        f"/wp-json/wp/v2/posts/{article_id}", "/wp-json/wp/v2/posts",
    ]


@pytest.mark.parametrize("location", ["/another-path", "https://example.org/elsewhere"])
def test_authenticated_redirect_is_rejected(location):
    requests = []

    def handler(request):
        requests.append(request)
        assert len(requests) == 1
        return httpx.Response(302, headers={"Location": location})

    with authenticated_client(handler) as client, pytest.raises(APIRequestError) as exc:
        client.get_trending_article_summaries()
    assert exc.value.status_code == 302


@pytest.mark.parametrize("status", [400, 401, 403, 429, 503])
def test_http_failure(status):
    def handler(request):
        return httpx.Response(status, json={"message": "private upstream detail"})

    with authenticated_client(handler) as client, pytest.raises(APIRequestError) as exc:
        client.get_trending_article_summaries()
    assert exc.value.status_code == status
    assert "fixture-only" not in str(exc.value)
    assert "private upstream detail" not in str(exc.value)


@pytest.mark.parametrize(
    ("failure", "expected"),
    [(httpx.ReadTimeout, APITimeoutError), (httpx.ConnectError, APIRequestError)],
)
def test_transport_failure(failure, expected):
    def handler(request):
        raise failure("simulated failure", request=request)

    with authenticated_client(handler) as client, pytest.raises(expected):
        client.get_trending_article_summaries()


@pytest.mark.parametrize("body", [b"invalid JSON", b"[]", b"{}"])
def test_invalid_payload(body):
    def handler(request):
        return httpx.Response(200, content=body)

    with authenticated_client(handler) as client, pytest.raises(InvalidResponseError):
        client.get_trending_article_summaries()


def test_malformed_story_rejects_entire_response(trending_raw):
    del trending_raw["stories"][1]["id"]

    def handler(request):
        return httpx.Response(200, json=trending_raw)

    with authenticated_client(handler) as client, pytest.raises(InvalidResponseError):
        client.get_trending_article_summaries()
