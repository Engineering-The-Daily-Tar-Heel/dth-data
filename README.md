# dth-data

A shared Python library for retrieving, validating, and normalizing
data for The Daily Tar Heel's digital products.

## Features

- SNO WordPress REST API integration
- Article and article summary retrieval
- Automatic request batching and deduplication
- Article ID extraction from URLs
- Pydantic data validation
- HTML sanitization and plain-text extraction
- Responsive image metadata
- Structured exception handling

## Requirements

- Python 3.12+
- uv (recommended)

## Development setup

Clone the repository and install dependencies.

```bash
uv sync --locked
```

## Usage

### Retrieve an article

```python
from dth_data import SNOClient

with SNOClient() as client:
    article = client.get_article(494871)

print(article.title)
print(article.authors)
print(article.content_html)
```

### Retrieve an article by URL

```python
from dth_data import SNOClient, extract_article_id

url = "https://dailytarheel.com/494871/"

with SNOClient() as client:
    article = client.get_article(extract_article_id(url))
```

### Retrieve multiple articles

```python
from dth_data import SNOClient

with SNOClient() as client:
    articles = client.get_articles([494871, 494957, 494970])

for article_id, article in articles.items():
    print(article_id, article.title)
```

Requests are automatically deduplicated and divided into batches
of up to 100 article IDs.

### Retrieve article summaries

```python
from dth_data import SNOClient

with SNOClient() as client:
    summaries = client.get_article_summaries([494871, 494957])

for summary in summaries.values():
    print(summary.title)
    print(summary.excerpt)
```

### Handle missing articles

By default, batch retrieval raises an exception if any requested
articles are missing.

```python
from dth_data import SNOClient, MissingArticlesError

with SNOClient() as client:
    try:
        articles = client.get_articles([494871, 999999999])
    except MissingArticlesError as error:
        print(error.article_ids)
```

Use `strict=False` to return available articles.

```python
with SNOClient() as client:
    articles = client.get_articles(
        [494871, 999999999],
        strict=False,
    )
```

### Serialize articles

```python
print(article.model_dump_json(indent=2, exclude_none=True))
```

## Data models

| Model | Description |
|---|---|
| Article | Full article with sanitized HTML content |
| ArticleSummary | Lightweight article metadata |
| Author | Author information and profile |
| Image | Image metadata and available variants |
| ImageVariant | Individual image resolution |

## Exceptions

| Exception | Description |
|---|---|
| DTHDataError | Base library exception |
| APIRequestError | HTTP or network failure |
| APITimeoutError | Request timeout |
| ArticleNotFoundError | Individual article not found |
| MissingArticlesError | Missing articles in a batch |
| InvalidResponseError | Unexpected or malformed API response |

## Testing

Run the test suite.

```bash
uv run pytest
```

Run tests with branch coverage.

```bash
uv run pytest --cov=dth_data --cov-branch --cov-report=term-missing
```

CI requires a minimum of 95% coverage.

## Maintainers

The Daily Tar Heel Engineering Desk