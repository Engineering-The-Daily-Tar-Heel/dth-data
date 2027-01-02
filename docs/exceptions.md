# Handling errors

[README](../README.md) · [SNO usage](integrations/sno.md) · [Exception definitions](../src/dth_data/exceptions.py)

Catch specific exceptions first. Both `ArticleNotFoundError` and `APITimeoutError` inherit from `APIRequestError`. All three belong to the `DTHDataError` family, along with `MissingArticlesError` and `InvalidResponseError`. Local argument checks raise Python’s built-in `ValueError`.

| Exception | Trigger | Useful response |
| --- | --- | --- |
| `ValueError` | Invalid article URL, missing trending credentials, incomplete credentials or invalid query bounds | Correct the input before retrying. |
| `ArticleNotFoundError` | A single article request returned 404 | Check `error.article_id` and the original URL. |
| `MissingArticlesError` | A strict batch omitted requested IDs | Inspect `error.article_ids`. Choose `strict=False` only if omissions are acceptable. |
| `APITimeoutError` | HTTPX timed out | Apply a bounded retry policy in the caller if appropriate. |
| `APIRequestError` | An HTTP or transport failure | Inspect `error.status_code`. It can be `None` when no HTTP response arrived. |
| `InvalidResponseError` | Malformed JSON, an unexpected shape or a failed provider schema check | Inspect a redacted example and compare it with the schema. One invalid story can invalidate a whole page. |
| `DTHDataError` | Base class for library failures | Catch at a job boundary when all library errors share a recovery policy. |

## Handle a missing story separately from a timeout

```python
from dth_data import (
    APIRequestError,
    APITimeoutError,
    ArticleNotFoundError,
    InvalidResponseError,
    SNOClient,
)

with SNOClient() as client:
    try:
        article = client.get_article(494945)
    except ArticleNotFoundError as error:
        print("Missing story", error.article_id)
    except APITimeoutError:
        print("SNO timed out")
    except APIRequestError as error:
        print("SNO request failed", error.status_code)
    except InvalidResponseError:
        print("Unexpected SNO response")
    else:
        print(article.title)
```

## Diagnose a trending failure

- A local credential error happens before any HTTP request. Supply both nonblank constructor arguments.
- For HTTP 401, confirm the WordPress login and Application Password belong to the same account. Avoid retrying unchanged credentials in a loop.
- For HTTP 429, slow down. For a transient timeout or 5xx response, the caller can retry with a limit and backoff.
- For a redirect, confirm the configured destination. The authenticated client deliberately stops at the redirect.

When publishing a feed, keep the last valid output on failure. A successful empty list is a different case. Decide explicitly whether the product should display an empty state. Avoid logging authorization headers, raw authenticated responses or unredacted validation traces.
