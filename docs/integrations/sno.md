# SNO client

[README](../../README.md) · [Models](../models.md) · [Exceptions](../exceptions.md)

Use a single `SNOClient` context for related requests. It reuses HTTP connections and closes them when the block exits. If you create a client outside a context manager, call `close()` when finished.

## Choose a method

| Method | Returns | Use it for |
| --- | --- | --- |
| `get_article(article_id)` | `Article` | Reading one full story |
| `get_article_summary(article_id)` | `ArticleSummary` | One link preview |
| `get_articles(article_ids, strict=True)` | `dict[int, Article]` | A curated set of full stories |
| `get_article_summaries(article_ids, strict=True)` | `dict[int, ArticleSummary]` | Cards for a list of known IDs |
| `get_latest_articles(limit=10, page=1)` | `list[Article]` | One chronological page with full bodies |
| `get_latest_article_summaries(limit=10, page=1)` | `list[ArticleSummary]` | A homepage feed |
| `get_trending_article_summaries(...)` | `TrendingResult` | A ranked feed with SNO generation time and window metadata |

Pass all options by keyword. The article ID or list of IDs can be positional. Examples below run in Python from a synced checkout.

## Retrieve a story by URL

```python
from dth_data import SNOClient, extract_article_id

article_id = extract_article_id("https://dailytarheel.com/494945/")
with SNOClient() as client:
    article = client.get_article(article_id)

print(article.title)
print(article.content_html[:200])
```

`extract_article_id()` reads the first path segment locally. It accepts a positive ASCII decimal ID on HTTP or HTTPS URLs at `dailytarheel.com` or `www.dailytarheel.com`. An invalid URL raises `ValueError`. A valid URL can still point to a missing story.

## Retrieve a curated collection

```python
from dth_data import SNOClient

ids = [494945, 495028, 494970]
with SNOClient() as client:
    cards = client.get_article_summaries(ids, strict=False)

for article_id in ids:
    card = cards.get(article_id)
    if card is not None:
        print(card.title)
```

Both batch methods deduplicate IDs before splitting requests into groups of up to 100. An empty input returns an empty dictionary without an HTTP request. Dictionary keys are integers. Model IDs are strings. Iterating over the original list gives you editorial ordering and repeats any deliberately repeated IDs.

By default, missing IDs raise `MissingArticlesError`. Use `strict=False` when partial results are acceptable. Network and validation failures still raise exceptions.

## Retrieve the latest articles

```python
from dth_data import SNOClient

seen = set()
with SNOClient() as client:
    for page in (1, 2):
        stories = client.get_latest_article_summaries(limit=10, page=page)
        for story in stories:
            if story.id not in seen:
                print(story.published_at, story.title)
                seen.add(story.id)
        if len(stories) < 10:
            break
```

Each call requests one page of published posts, newest first. Set `limit` from 1 to 100 and `page` to 1 or higher. Keep the page size fixed while paging. New publications can shift page boundaries. The example suppresses repeated IDs across pages. These methods return lists without total-page metadata. A rejected page request raises `APIRequestError`.

## Retrieve trending summaries

Use a dedicated WordPress Subscriber account and an Application Password. For a local check, run `uv run python` in a terminal and enter the example below. Enter the password only at the hidden prompt.

```python
from getpass import getpass
from dth_data import SNOClient

with SNOClient(
    username=input("WordPress username: "),
    application_password=getpass("Application Password: "),
) as client:
    result = client.get_trending_article_summaries(
        limit=5,
        category="sports",
        include_children=True,
    )

print(result.generated_at)
for story in result.articles:
    print(story.title, story.url)
```

For a backend job, load both values from its secret store and pass them to the constructor. The client attaches Basic Auth only to the HTTPS trending request and rejects redirects for that request. Keep credentials out of frontend bundles, fixtures and logs.

| Keyword | Default | Meaning and accepted values |
| --- | --- | --- |
| `limit` | `10` | 1–15 stories, sent as `per_page` |
| `offset` | `0` | 0–10 results to skip |
| `view_days` | `7` | Readership window of 1, 7, 14, 30 or 90 days |
| `published_days` | `30` | Publication window of 7, 30, 90, 180 or 365 days. Use 0 for any date. |
| `category` | `None` | Optional category slug |
| `tag` | `None` | Optional tag slug |
| `include_children` | `False` | Include subcategories |
| `exclude_missing_images` | `False` | Require a featured image |

SNO reports that rankings may be cached for up to 15 minutes. Use `result.generated_at` for the ranking time. Record retrieval time separately if needed. The client preserves the returned order. With an offset, the first returned item may be partway down the ranking.

Trending returns previews in one request. For full content, follow the selected story’s URL or call `client.get_article(int(story.id))` on an open client. Readership counts are excluded. Confirm redistribution permissions before publishing a ranked feed.
