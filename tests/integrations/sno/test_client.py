from copy import deepcopy

import httpx
import pytest

from dth_data.exceptions import (
    APIRequestError,
    APITimeoutError,
    ArticleNotFoundError,
    DTHDataError,
    InvalidResponseError,
    MissingArticlesError,
)
from dth_data.integrations.sno.client import SNOClient
from dth_data.models import Article, ArticleSummary

# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------


def make_article(raw: dict, article_id: int) -> dict:
    """Create an independent SNO article with a specific ID."""
    article = deepcopy(raw)
    article["id"] = article_id
    article["title"]["rendered"] = f"Article {article_id}"

    return article


def make_client(handler) -> SNOClient:
    """Create a client backed by a mock HTTP transport."""
    return SNOClient(
        transport=httpx.MockTransport(handler),
    )


# -------------------------------------------------------------------
# Client lifecycle
# -------------------------------------------------------------------


def test_client_context_manager():
    client = make_client(
        lambda request: httpx.Response(200),
    )

    with client as active_client:
        assert active_client is client
        assert not client._client.is_closed

    assert client._client.is_closed


def test_client_close():
    client = make_client(
        lambda request: httpx.Response(200),
    )

    assert not client._client.is_closed

    client.close()

    assert client._client.is_closed


def test_client_close_is_idempotent():
    client = make_client(
        lambda request: httpx.Response(200),
    )

    client.close()
    client.close()

    assert client._client.is_closed


def test_client_closes_after_exception():
    client = make_client(
        lambda request: httpx.Response(200),
    )

    with pytest.raises(RuntimeError, match="Test failure"), client:
        raise RuntimeError("Test failure")

    assert client._client.is_closed


# -------------------------------------------------------------------
# Single article retrieval
# -------------------------------------------------------------------


def test_get_article(sno_article_raw):
    def handler(request):
        return httpx.Response(200, json=sno_article_raw)

    with make_client(handler) as client:
        article = client.get_article(494871)

    assert isinstance(article, Article)
    assert article.id == "494871"
    assert article.title == (
        "Three UNC men’s soccer athletes selected "
        "in MLS SuperDraft 2027"
    )
    assert article.source == "dailytarheel"
    assert article.content_html
    assert article.authors[0].name == "Colby Cotrone"


def test_get_article_request(sno_article_raw):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json=sno_article_raw)

    with make_client(handler) as client:
        client.get_article(494871)

    assert len(requests) == 1

    request = requests[0]

    assert request.method == "GET"
    assert request.url.scheme == "https"
    assert request.url.host == "dailytarheel.com"
    assert request.url.path == "/wp-json/wp/v2/posts/494871"
    assert request.url.params["_embed"] == (
        "wp:featuredmedia,wp:term"
    )


def test_get_article_summary(sno_article_raw):
    def handler(request):
        return httpx.Response(200, json=sno_article_raw)

    with make_client(handler) as client:
        summary = client.get_article_summary(494871)

    assert isinstance(summary, ArticleSummary)
    assert not isinstance(summary, Article)
    assert summary.id == "494871"
    assert summary.authors[0].name == "Colby Cotrone"
    assert not hasattr(summary, "content_html")


def test_get_article_preserves_metadata(sno_article_raw):
    def handler(request):
        return httpx.Response(200, json=sno_article_raw)

    with make_client(handler) as client:
        article = client.get_article(494871)

    assert article.categories == ["Men's Soccer", "Sports"]
    assert article.featured_image is not None
    assert article.featured_image.width == 1800
    assert article.featured_image.height == 1200
    assert article.published_at.tzinfo is not None


def test_get_article_without_embedded_data(sno_article_raw):
    raw = deepcopy(sno_article_raw)
    raw.pop("_embedded", None)

    def handler(request):
        return httpx.Response(200, json=raw)

    with make_client(handler) as client:
        article = client.get_article(494871)

    assert article.id == "494871"
    assert article.featured_image is None
    assert article.categories == []
    assert article.tags == []


# -------------------------------------------------------------------
# HTTP errors
# -------------------------------------------------------------------


def test_article_not_found():
    def handler(request):
        return httpx.Response(
            404,
            json={
                "code": "rest_post_invalid_id",
                "message": "Invalid post ID.",
            },
        )

    with make_client(handler) as client, pytest.raises(ArticleNotFoundError) as exc:
        client.get_article(999999999)

    assert exc.value.article_id == 999999999
    assert exc.value.status_code == 404
    assert isinstance(exc.value, APIRequestError)
    assert isinstance(exc.value, DTHDataError)


def test_article_summary_not_found():
    def handler(request):
        return httpx.Response(404)

    with make_client(handler) as client, pytest.raises(ArticleNotFoundError) as exc:
        client.get_article_summary(999999999)

    assert exc.value.article_id == 999999999
    assert exc.value.status_code == 404


@pytest.mark.parametrize(
    "status_code",
    [400, 401, 403, 429, 500, 502, 503, 504],
)
def test_http_error(status_code):
    def handler(request):
        return httpx.Response(
            status_code,
            json={"message": "API request failed"},
        )

    with make_client(handler) as client, pytest.raises(APIRequestError) as exc:
        client.get_article(494871)

    assert type(exc.value) is APIRequestError
    assert exc.value.status_code == status_code
    assert isinstance(exc.value, DTHDataError)
    assert isinstance(exc.value.__cause__, httpx.HTTPStatusError)


def test_cloudflare_challenge():
    def handler(request):
        return httpx.Response(
            403,
            headers={
                "content-type": "text/html",
                "cf-mitigated": "challenge",
            },
            text="<html>Just a moment...</html>",
        )

    with make_client(handler) as client, pytest.raises(APIRequestError) as exc:
        client.get_article(494871)

    assert exc.value.status_code == 403


# -------------------------------------------------------------------
# Network errors
# -------------------------------------------------------------------


@pytest.mark.parametrize(
    "exception_type",
    [
        httpx.ConnectTimeout,
        httpx.ReadTimeout,
        httpx.WriteTimeout,
        httpx.PoolTimeout,
    ],
)
def test_request_timeout(exception_type):
    def handler(request):
        raise exception_type(
            "Request timed out",
            request=request,
        )

    with make_client(handler) as client, pytest.raises(APITimeoutError) as exc:
        client.get_article(494871)

    assert isinstance(exc.value, APIRequestError)
    assert isinstance(exc.value, DTHDataError)
    assert isinstance(exc.value.__cause__, exception_type)


@pytest.mark.parametrize(
    "exception_type",
    [
        httpx.ConnectError,
        httpx.ReadError,
        httpx.WriteError,
        httpx.RemoteProtocolError,
    ],
)
def test_network_error(exception_type):
    def handler(request):
        raise exception_type(
            "Network failure",
            request=request,
        )

    with make_client(handler) as client, pytest.raises(APIRequestError) as exc:
        client.get_article(494871)

    assert type(exc.value) is APIRequestError
    assert isinstance(exc.value, DTHDataError)
    assert isinstance(exc.value.__cause__, exception_type)


# -------------------------------------------------------------------
# Invalid responses
# -------------------------------------------------------------------


@pytest.mark.parametrize(
    "content",
    [
        b"invalid json",
        b"",
        b"<html>Unexpected response</html>",
        b'{"id":',
    ],
)
def test_malformed_json(content):
    def handler(request):
        return httpx.Response(200, content=content)

    with make_client(handler) as client, pytest.raises(InvalidResponseError) as exc:
        client.get_article(494871)

    assert isinstance(exc.value, DTHDataError)


@pytest.mark.parametrize(
    "payload",
    [
        {},
        [],
        {"id": 494871},
        {"id": "invalid"},
        {"message": "Unexpected response"},
    ],
)
def test_invalid_article_schema(payload):
    def handler(request):
        return httpx.Response(200, json=payload)

    with make_client(handler) as client, pytest.raises(InvalidResponseError):
        client.get_article(494871)


@pytest.mark.parametrize(
    "field",
    [
        "id",
        "title",
        "content",
        "date_gmt",
        "link",
    ],
)
def test_missing_required_field(sno_article_raw, field):
    raw = deepcopy(sno_article_raw)
    raw.pop(field)

    def handler(request):
        return httpx.Response(200, json=raw)

    with make_client(handler) as client, pytest.raises(InvalidResponseError):
        client.get_article(494871)


# -------------------------------------------------------------------
# Batch retrieval
# -------------------------------------------------------------------


def test_get_articles(sno_article_raw):
    article_ids = [494957, 494970, 494945]

    payload = [
        make_article(sno_article_raw, article_id)
        for article_id in article_ids
    ]

    def handler(request):
        return httpx.Response(200, json=payload)

    with make_client(handler) as client:
        articles = client.get_articles(article_ids)

    assert isinstance(articles, dict)
    assert list(articles) == article_ids
    assert len(articles) == 3

    for article_id, article in articles.items():
        assert isinstance(article, Article)
        assert article.id == str(article_id)
        assert article.title == f"Article {article_id}"


def test_get_articles_request(sno_article_raw):
    requests = []
    article_ids = [494957, 494970, 494945]

    def handler(request):
        requests.append(request)

        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, article_id)
                for article_id in article_ids
            ],
        )

    with make_client(handler) as client:
        client.get_articles(article_ids)

    assert len(requests) == 1

    request = requests[0]

    assert request.method == "GET"
    assert request.url.path == "/wp-json/wp/v2/posts"
    assert request.url.params["include"] == (
        "494957,494970,494945"
    )
    assert request.url.params["orderby"] == "include"
    assert request.url.params["per_page"] == "3"
    assert request.url.params["_embed"] == (
        "wp:featuredmedia,wp:term"
    )


def test_get_articles_preserves_requested_order(sno_article_raw):
    article_ids = [9, 3, 7, 1, 5]

    def handler(request):
        ids = request.url.params["include"].split(",")

        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, int(article_id))
                for article_id in ids
            ],
        )

    with make_client(handler) as client:
        articles = client.get_articles(article_ids)

    assert list(articles) == [9, 3, 7, 1, 5]


def test_get_articles_deduplicates_ids(sno_article_raw):
    requests = []

    def handler(request):
        requests.append(request)

        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, 1),
                make_article(sno_article_raw, 2),
                make_article(sno_article_raw, 3),
            ],
        )

    with make_client(handler) as client:
        articles = client.get_articles(
            [1, 2, 1, 3, 2, 3],
        )

    assert len(requests) == 1
    assert requests[0].url.params["include"] == "1,2,3"
    assert requests[0].url.params["per_page"] == "3"
    assert list(articles) == [1, 2, 3]


def test_get_articles_empty():
    def handler(request):
        pytest.fail("Empty input should not make an API request")

    with make_client(handler) as client:
        articles = client.get_articles([])

    assert articles == {}


def test_get_articles_single_id(sno_article_raw):
    def handler(request):
        return httpx.Response(
            200,
            json=[sno_article_raw],
        )

    with make_client(handler) as client:
        articles = client.get_articles([494871])

    assert len(articles) == 1
    assert isinstance(articles[494871], Article)
    assert articles[494871].id == "494871"


def test_get_articles_does_not_mutate_input(sno_article_raw):
    article_ids = [3, 1, 2, 3]
    original = article_ids.copy()

    def handler(request):
        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, article_id)
                for article_id in [3, 1, 2]
            ],
        )

    with make_client(handler) as client:
        client.get_articles(article_ids)

    assert article_ids == original


# -------------------------------------------------------------------
# Batch boundaries
# -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("count", "expected_batch_sizes"),
    [
        (1, [1]),
        (99, [99]),
        (100, [100]),
        (101, [100, 1]),
        (150, [100, 50]),
        (200, [100, 100]),
        (201, [100, 100, 1]),
        (250, [100, 100, 50]),
    ],
)
def test_batch_boundaries(
    sno_article_raw,
    count,
    expected_batch_sizes,
):
    article_ids = list(range(1, count + 1))
    batches = []

    def handler(request):
        ids = [
            int(value)
            for value in request.url.params["include"].split(",")
        ]

        batches.append(ids)

        assert int(request.url.params["per_page"]) == len(ids)
        assert len(ids) <= 100

        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, article_id)
                for article_id in ids
            ],
        )

    with make_client(handler) as client:
        articles = client.get_articles(article_ids)

    assert len(articles) == count
    assert list(articles) == article_ids

    assert [len(batch) for batch in batches] == (
        expected_batch_sizes
    )

    flattened_ids = [
        article_id
        for batch in batches
        for article_id in batch
    ]

    assert flattened_ids == article_ids


def test_deduplication_before_batching(sno_article_raw):
    article_ids = list(range(1, 101)) * 3
    requests = []

    def handler(request):
        requests.append(request)

        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, article_id)
                for article_id in range(1, 101)
            ],
        )

    with make_client(handler) as client:
        articles = client.get_articles(article_ids)

    assert len(requests) == 1
    assert len(articles) == 100


# -------------------------------------------------------------------
# Missing articles
# -------------------------------------------------------------------


def test_missing_articles_strict(sno_article_raw):
    def handler(request):
        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, 1),
                make_article(sno_article_raw, 3),
            ],
        )

    with make_client(handler) as client, pytest.raises(MissingArticlesError) as exc:
        client.get_articles([1, 2, 3])

    assert exc.value.article_ids == [2]
    assert isinstance(exc.value, DTHDataError)


def test_missing_articles_non_strict(sno_article_raw):
    def handler(request):
        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, 1),
                make_article(sno_article_raw, 3),
            ],
        )

    with make_client(handler) as client:
        articles = client.get_articles(
            [1, 2, 3],
            strict=False,
        )

    assert list(articles) == [1, 3]
    assert 2 not in articles


def test_multiple_missing_articles(sno_article_raw):
    def handler(request):
        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, 1),
                make_article(sno_article_raw, 3),
            ],
        )

    with make_client(handler) as client, pytest.raises(MissingArticlesError) as exc:
        client.get_articles([1, 5, 3, 2, 4])

    assert exc.value.article_ids == [5, 2, 4]


def test_duplicate_missing_articles(sno_article_raw):
    def handler(request):
        return httpx.Response(
            200,
            json=[make_article(sno_article_raw, 1)],
        )

    with make_client(handler) as client, pytest.raises(MissingArticlesError) as exc:
        client.get_articles([1, 2, 2, 2])

    assert exc.value.article_ids == [2]


def test_all_articles_missing_strict():
    def handler(request):
        return httpx.Response(200, json=[])

    with make_client(handler) as client, pytest.raises(MissingArticlesError) as exc:
        client.get_articles([1, 2, 3])

    assert exc.value.article_ids == [1, 2, 3]


def test_all_articles_missing_non_strict():
    def handler(request):
        return httpx.Response(200, json=[])

    with make_client(handler) as client:
        articles = client.get_articles(
            [1, 2, 3],
            strict=False,
        )

    assert articles == {}


def test_missing_articles_across_batches(sno_article_raw):
    article_ids = list(range(1, 251))
    missing = [5, 120, 240]

    def handler(request):
        ids = [
            int(value)
            for value in request.url.params["include"].split(",")
        ]

        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, article_id)
                for article_id in ids
                if article_id not in missing
            ],
        )

    with make_client(handler) as client, pytest.raises(MissingArticlesError) as exc:
        client.get_articles(article_ids)

    assert exc.value.article_ids == missing


# -------------------------------------------------------------------
# Batch errors
# -------------------------------------------------------------------


@pytest.mark.parametrize(
    "status_code",
    [403, 404, 429, 500, 503],
)
def test_batch_http_error(status_code):
    def handler(request):
        return httpx.Response(status_code)

    with make_client(handler) as client, pytest.raises(APIRequestError) as exc:
        client.get_articles([1, 2, 3])

    assert type(exc.value) is APIRequestError
    assert exc.value.status_code == status_code


def test_batch_timeout():
    def handler(request):
        raise httpx.ReadTimeout(
            "Request timed out",
            request=request,
        )

    with make_client(handler) as client, pytest.raises(APITimeoutError):
        client.get_articles([1, 2, 3])


def test_batch_malformed_json():
    def handler(request):
        return httpx.Response(
            200,
            content=b"invalid JSON",
        )

    with make_client(handler) as client, pytest.raises(InvalidResponseError):
        client.get_articles([1, 2, 3])


def test_batch_invalid_response_shape(sno_article_raw):
    def handler(request):
        return httpx.Response(
            200,
            json=sno_article_raw,
        )

    with make_client(handler) as client, pytest.raises(InvalidResponseError):
        client.get_articles([494871])


def test_batch_invalid_article(sno_article_raw):
    def handler(request):
        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, 1),
                {"id": 2},
                make_article(sno_article_raw, 3),
            ],
        )

    with make_client(handler) as client, pytest.raises(InvalidResponseError):
        client.get_articles([1, 2, 3])


def test_non_strict_does_not_suppress_http_errors():
    def handler(request):
        return httpx.Response(500)

    with make_client(handler) as client, pytest.raises(APIRequestError) as exc:
        client.get_articles([1, 2], strict=False)

    assert exc.value.status_code == 500


def test_non_strict_does_not_suppress_invalid_responses():
    def handler(request):
        return httpx.Response(
            200,
            json=[{"id": "invalid"}],
        )

    with make_client(handler) as client, pytest.raises(InvalidResponseError):
        client.get_articles([1, 2], strict=False)


def test_failure_during_second_batch(sno_article_raw):
    requests = []

    def handler(request):
        requests.append(request)

        if len(requests) == 2:
            return httpx.Response(503)

        ids = [
            int(value)
            for value in request.url.params["include"].split(",")
        ]

        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, article_id)
                for article_id in ids
            ],
        )

    with make_client(handler) as client, pytest.raises(APIRequestError) as exc:
        client.get_articles(list(range(1, 251)))

    assert exc.value.status_code == 503
    assert len(requests) == 2


# -------------------------------------------------------------------
# Batch article summaries
# -------------------------------------------------------------------


def test_get_article_summaries(sno_article_raw):
    article_ids = [1, 2, 3]

    def handler(request):
        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, article_id)
                for article_id in article_ids
            ],
        )

    with make_client(handler) as client:
        summaries = client.get_article_summaries(article_ids)

    assert list(summaries) == article_ids

    for article_id, summary in summaries.items():
        assert isinstance(summary, ArticleSummary)
        assert not isinstance(summary, Article)
        assert summary.id == str(article_id)
        assert summary.title == f"Article {article_id}"
        assert not hasattr(summary, "content_html")


def test_article_summaries_empty():
    def handler(request):
        pytest.fail("Empty input should not make an API request")

    with make_client(handler) as client:
        summaries = client.get_article_summaries([])

    assert summaries == {}


def test_article_summaries_missing_strict(sno_article_raw):
    def handler(request):
        return httpx.Response(
            200,
            json=[make_article(sno_article_raw, 1)],
        )

    with make_client(handler) as client, pytest.raises(MissingArticlesError) as exc:
        client.get_article_summaries([1, 2])

    assert exc.value.article_ids == [2]


def test_article_summaries_missing_non_strict(sno_article_raw):
    def handler(request):
        return httpx.Response(
            200,
            json=[make_article(sno_article_raw, 1)],
        )

    with make_client(handler) as client:
        summaries = client.get_article_summaries(
            [1, 2],
            strict=False,
        )

    assert list(summaries) == [1]
    assert isinstance(summaries[1], ArticleSummary)

# -------------------------------------------------------------------
# Latest article retrieval
# -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("fetch", "model"),
    [
        (SNOClient.get_latest_articles, Article),
        (SNOClient.get_latest_article_summaries, ArticleSummary),
    ],
)
@pytest.mark.parametrize(
    ("kwargs", "limit", "page"),
    [
        ({}, 10, 1),
        ({"limit": 3, "page": 2}, 3, 2),
        ({"limit": 1}, 1, 1),
        ({"limit": 100}, 100, 1),
    ],
)
def test_latest_posts(sno_article_raw, fetch, model, kwargs, limit, page):
    requests = []
    ids = [103, 101, 102][:limit]

    def handler(request):
        requests.append(request)

        return httpx.Response(
            200,
            json=[
                make_article(sno_article_raw, i)
                for i in ids
            ],
        )

    with make_client(handler) as client:
        articles = fetch(client, **kwargs)

    assert len(requests) == 1

    request = requests[0]

    assert request.method == "GET"
    assert request.url.path == "/wp-json/wp/v2/posts"

    assert dict(request.url.params) == {
        "per_page": str(limit),
        "page": str(page),
        "orderby": "date",
        "order": "desc",
        "status": "publish",
        "_embed": "wp:featuredmedia,wp:term",
    }

    assert isinstance(articles, list)
    assert [a.id for a in articles] == [str(i) for i in ids]
    assert all(type(a) is model for a in articles)


@pytest.mark.parametrize(
    "fetch",
    [
        SNOClient.get_latest_articles,
        SNOClient.get_latest_article_summaries,
    ],
)
def test_latest_empty_response(fetch):
    with make_client(
        lambda request: httpx.Response(200, json=[])
    ) as client:
        assert fetch(client) == []

@pytest.mark.parametrize(
    "fetch",
    [
        SNOClient.get_latest_articles,
        SNOClient.get_latest_article_summaries,
    ],
)
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("limit", -1),
        ("limit", 0),
        ("limit", 101),
        ("page", 0),
        ("page", -1),
    ],
)
def test_latest_invalid_arguments(fetch, field, value):
    def handler(request):
        pytest.fail(
            "Invalid arguments should never reach WordPress"
        )

    with (
        make_client(handler) as client,
        pytest.raises(ValueError, match=field),
    ):
        fetch(client, **{field: value})


@pytest.mark.parametrize(
    "body",
    [
        b"invalid json",
        b"{}",
        b'[{"id":"bad"}]',
    ],
)
def test_latest_invalid_response(body):
    def handler(request):
        return httpx.Response(
            200,
            content=body,
        )

    with (
        make_client(handler) as client,
        pytest.raises(InvalidResponseError),
    ):
        client.get_latest_articles()


def test_latest_partial_failure(sno_article_raw):
    def handler(request):
        return httpx.Response(
            200,
            json=[
                sno_article_raw,
                {},
            ],
        )

    with (
        make_client(handler) as client,
        pytest.raises(InvalidResponseError),
    ):
        client.get_latest_article_summaries()


@pytest.mark.parametrize(
    "status",
    [400, 429, 503],
)
def test_latest_http_error(status):
    def handler(request):
        return httpx.Response(status)

    with (
        make_client(handler) as client,
        pytest.raises(APIRequestError) as exc,
    ):
        client.get_latest_articles()

    assert exc.value.status_code == status


def test_latest_timeout():
    def handler(request):
        raise httpx.ReadTimeout(
            "Timed out",
            request=request,
        )

    with (
        make_client(handler) as client,
        pytest.raises(APITimeoutError),
    ):
        client.get_latest_article_summaries()

