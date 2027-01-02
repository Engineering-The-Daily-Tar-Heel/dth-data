# dth-data

Python tools for retrieving and normalizing articles from The Daily Tar Heel. Use the same article previews for a latest feed, a curated collection or a trending list. Fetch the full story when you need its HTML.
## Installation

Requires Python 3.12 or newer.

### Using uv (recommended)

From your project's root directory:

```bash
uv add git+https://github.com/Engineering-The-Daily-Tar-Heel/dth-data.git --tag v0.2.0
```

### Using pip

```bash
pip install "dth-data @ git+https://github.com/Engineering-The-Daily-Tar-Heel/dth-data.git@v0.2.0"
```

### Verifying installation

```python
from dth_data import SNOClient

with SNOClient() as client:
    articles = client.get_latest_article_summaries(limit=5)

    for article in articles:
        print(article.title)
```

### Versioning

We recommend pinning dependencies to a specific release tag
to ensure reproducible builds and prevent unexpected changes.

Available versions can be found on the
[GitHub Tags page](https://github.com/Engineering-The-Daily-Tar-Heel/dth-data/tags).

## Set up a local checkout

Install Python 3.12 or newer and [uv](https://docs.astral.sh/uv/). Then run the following commands.

```bash
git clone https://github.com/Engineering-The-Daily-Tar-Heel/dth-data.git
cd dth-data
uv sync --locked --dev
```

## Print the latest headlines

Run this from the repository root. It makes one live request to the public WordPress API. Trending is the only current method that requires credentials.

```bash
uv run python - <<'PY'
from dth_data import SNOClient

with SNOClient() as client:
    stories = client.get_latest_article_summaries(limit=10)

for story in stories:
    print(story.title, story.url)
PY
```

## Documentation

| I want to… | Start here |
| --- | --- |
| Retrieve articles by ID or URL, paginate results or authenticate for trending | [SNO usage](docs/integrations/sno.md) |
| See available fields and serialize results | [Data models](docs/models.md) |
| Handle missing stories, timeouts and invalid responses | [Exceptions](docs/exceptions.md) |
| Trace a request through the client, schemas and parsers | [Architecture](docs/architecture.md) |
| Run coverage checks or add an integration | [Development](docs/development.md) |

## Run the tests

```bash
uv run --locked pytest -q
```

The tests use local fixtures and mock HTTP responses. They run without a WordPress account.

Maintained by the Engineering Desk at The Daily Tar Heel.
