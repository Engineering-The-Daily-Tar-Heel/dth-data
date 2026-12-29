from urllib.parse import urlsplit

_ALLOWED_HOSTS = {
    "dailytarheel.com",
    "www.dailytarheel.com",
}


def extract_article_id(url: str) -> int:
    """Extract a SNO article ID from a Daily Tar Heel URL."""

    parsed = urlsplit(url.strip())

    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Article URL must use HTTP or HTTPS")

    if parsed.hostname not in _ALLOWED_HOSTS:
        raise ValueError("Article URL must belong to The Daily Tar Heel")

    first_segment = parsed.path.strip("/").split("/")[0]

    if not first_segment.isascii() or not first_segment.isdecimal():
        raise ValueError(f"Could not extract article ID from URL: {url}")

    article_id = int(first_segment)

    if article_id <= 0:
        raise ValueError("Article ID must be positive")

    return article_id