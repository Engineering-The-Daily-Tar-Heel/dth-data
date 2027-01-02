# Data models

[README](../README.md) · [SNO usage](integrations/sno.md)

Applications consume the Pydantic models in [models/](../src/dth_data/models/). The SNO schemas describe upstream payloads and can change independently.

## ArticleSummary

Use this model for a story card. The latest and trending methods both produce it.

| Field | Type | Notes |
| --- | --- | --- |
| `id` | `str` | Convert with `int(story.id)` for SNO client lookups. |
| `title`, `url`, `source` | `str` | Headline, story link and source identifier. SNO uses `dailytarheel`. |
| `published_at` | aware datetime | SNO parsers convert publication time to UTC. |
| `authors` | `list[Author]` | May be empty. Preserve byline order. |
| `subtitle`, `excerpt` | optional strings | Prefer `story.subtitle or story.excerpt` for a single preview line. |
| `featured_image` | optional `Image` | Allow a text-only card. |

## Article

`Article` extends `ArticleSummary` with `slug`, sanitized `content_html`, an aware `updated_at` timestamp, optional `kicker` and `dateline`, plus `categories` and `tags` as lists of strings. Check category names before displaying them. A provider may use categories for internal labeling.

## Authors and images

| Model | Fields | Rendering notes |
| --- | --- | --- |
| `Author` | Required `name`. Optional string `id`, `job_title` and `profile_url`. | A byline can exist without a staff profile. |
| `Image` | Required `url`. Optional `alt`, `caption`, `credit`, `width` and `height`. A list of `variants`. | Original dimensions can be unknown even when variants have dimensions. |
| `ImageVariant` | `url` plus integer `width` and `height`. | SNO parsers sort variants by width and exclude the original URL. Check aspect ratios before mixing square and landscape crops. |

## TrendingResult

Import this type from `dth_data.models.trending`. The package root exports the article, author and image models.

| Field | Meaning |
| --- | --- |
| `generated_at` | Time SNO generated the rankings, normalized to UTC |
| `view_days` | Days of readership used to rank stories |
| `published_days` | Publication age window, with 0 allowing any age |
| `articles` | Ordered list of `ArticleSummary` objects |

The result omits raw views, comment counts, explicit ranks and full article bodies. Use `len(result.articles)` for the number returned.

## Serialize a list

```python
import json
from dth_data import SNOClient

with SNOClient() as client:
    cards = client.get_latest_article_summaries(limit=3)

payload = [card.model_dump(mode="json") for card in cards]
print(json.dumps(payload, ensure_ascii=False, indent=2))
```

For a single model, including a `TrendingResult`, use `model_dump_json()` to produce a JSON string. Use `model_dump(mode="json")` to obtain a dictionary for a larger payload. Pass `exclude_none=True` only if the consumer accepts missing keys.
