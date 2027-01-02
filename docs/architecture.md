# How an article becomes a DTH model

[README](../README.md) · [SNO usage](integrations/sno.md) · [Contributor guide](development.md)

Start at the public method in [SNOClient](../src/dth_data/integrations/sno/client.py). Follow the input through the matching [schema](../src/dth_data/integrations/sno/schemas/) and [parser](../src/dth_data/integrations/sno/parsers/). The [public models](models.md) define what the caller receives.

## Two paths to the same card

```mermaid
flowchart TD
    L["Latest summaries"] --> Q["_query_posts"]
    Q --> W["WordPress posts"]
    W --> A["SNOArticle"]
    A --> P["Article parser"]
    T["Trending summaries"] --> S["Authenticated trending request"]
    S --> R["SNOTrendingResponse"]
    R --> F["Trending parser"]
    P --> C["ArticleSummary"]
    F --> C
```

**Latest.** A call to `get_latest_article_summaries(limit=10)` requests one published page ordered by date. The collection helper embeds featured media and terms. A Pydantic type adapter validates the entire list. The parser joins writer names to staff taxonomy entries and extracts image variants. Callers receive the summaries in WordPress order.

**Trending.** A call to `get_trending_article_summaries(limit=10)` sends one authenticated request. SNO already supplies structured authors and image sizes. A separate parser creates summaries in ranking order and wraps them in `TrendingResult` with the upstream generation time and windows. A reader opening a story can trigger a separate full-article lookup.

## Why the parsers are separate

WordPress places headlines under `title.rendered` and decks under `meta.sno_deck`. Trending supplies `title` and `deck` directly. The two sources also encode images, bylines and timestamps differently. Keeping each mapping in one file lets a maintainer fix a provider change without tracing a chain of adapters.

Both paths share [text utilities](../src/dth_data/utils/html.py) and output types. Only full articles carry sanitized body HTML. Normalization does not guarantee that two upstream endpoints supply identical text or URLs.

## What the client owns

- One synchronous HTTPX client per instance provides connection reuse and a 15-second timeout setting. The context manager closes the client. Tests inject a mock transport at this boundary.
- `_request()` translates transport and HTTP failures into [library exceptions](exceptions.md). The trending call alone passes authentication and disables redirects.
- `_query_posts()` handles collection validation and embedding. ID-based retrieval additionally deduplicates, batches and checks for missing IDs. Latest retrieval controls pagination and chronological ordering.
- The public method chooses the parser. Input schemas describe SNO fields. Output models select what leaves the library. Keep analytics out of the public result and raw payloads out of logs.

## Where the library ends

A build script can request a curated list of article IDs. A planned DTH Today ingestion job can call the same client on a schedule, serialize the result and publish an approved snapshot to S3 for CloudFront delivery. The caller owns credential storage, refresh timing, retries, caching and publication permissions. These deployment choices stay outside the Python package.

When debugging, inspect the HTTP status first, then the schema for missing fields, then the parser for incorrect display values. If a correct result is stale in a product, compare the source timestamp with the consumer’s retrieval and cache times.
