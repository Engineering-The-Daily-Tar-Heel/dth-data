# Contributing to dth-data

[README](../README.md) · [Architecture](architecture.md) · [SNO reference](integrations/sno.md)

## Reproduce CI locally

From the repository root, use Python 3.12 and uv.

```bash
uv sync --locked --dev
uv run --no-sync pytest --cov=dth_data --cov-branch --cov-report=term-missing --cov-fail-under=95 -v
```

The [CI workflow](../.github/workflows/ci.yml) measures coverage with branches enabled and enforces a 95% minimum. Review the missing lines and branches to identify untested behavior.

## Run focused tests

```bash
uv run --locked pytest tests/integrations/sno/test_client.py -k latest -q
uv run --locked pytest tests/integrations/sno/trending -q
uv run --locked pytest tests/utils/test_html.py -q
```

Use [the test fixtures](../tests/fixtures/) for representative input. Each test should receive fresh data. The trending suite has its own [fixture setup](../tests/integrations/sno/trending/conftest.py) for synthetic rankings.

## Test at the HTTP boundary

This example exercises the public method, query construction and response validation without contacting WordPress.

```python
import httpx
from dth_data import SNOClient

def handler(request: httpx.Request) -> httpx.Response:
    assert request.url.path == "/wp-json/wp/v2/posts"
    assert request.url.params["per_page"] == "3"
    assert "authorization" not in request.headers
    return httpx.Response(200, json=[])

with SNOClient(transport=httpx.MockTransport(handler)) as client:
    assert client.get_latest_article_summaries(limit=3) == []
```

Test authentication with dummy credentials. Include a public request on the same client to catch credential leakage. Keep live checks separate from CI and use only an authorized account.

## Add an integration

1. Identify the reader-facing fields and document access, caching and redistribution constraints. Start with a synthetic response fixture containing both a complete and a minimal record.
2. Check [existing models](models.md) for a compatible return type. Define any new consumer-facing model in `src/dth_data/models/`.
3. Add provider schemas under `src/dth_data/integrations/<provider>/`. Mark optional fields deliberately. Test missing required values and malformed data.
4. Write an explicit parser for each distinct response shape. Reuse normalization utilities where the semantics match. Test time zones, missing images, empty fields and ordering.
5. Implement the smallest public client method that satisfies the use case. Validate arguments before sending requests. Keep secrets and AWS dependencies in the calling application.
6. Add mock transport tests for success, malformed responses, timeouts and HTTP errors. Cover partial results where they are meaningful.
7. Review public exports and type annotations. Update the integration guide, examples and README links. Run the full suite and review the diff.

## Before opening a pull request

Document any change to field names, return types or failure behavior. Explain how existing callers migrate. Keep fixtures free of real credentials, authorization headers and private analytics. Check that examples run from a fresh synced checkout.
