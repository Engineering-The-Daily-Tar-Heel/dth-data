import nh3
from bs4 import BeautifulSoup


def html_to_text(value: str | None) -> str | None:
    if not value:
        return None

    soup = BeautifulSoup(value, "html.parser")

    text = soup.get_text(separator=" ", strip=True)

    return text or None


ALLOWED_TAGS = {
    "p", "br",
    "h1", "h2", "h3", "h4", "h5", "h6",
    "strong", "b", "em", "i",
    "sup", "sub",
    "a",
    "ul", "ol", "li",
    "blockquote",
    "img", "figure", "figcaption",
    "table", "thead", "tbody", "tfoot", "tr", "td", "th",
    "hr",
}

ALLOWED_ATTRIBUTES = {
    "a": {"href", "title"},
    "img": {"src", "alt", "width", "height"},
    "td": {"colspan", "rowspan"},
    "th": {"colspan", "rowspan", "scope"},
}

ALLOWED_URL_SCHEMES = {
    "https",
    "http",
    "mailto",
}

def sanitize_html(value: str) -> str:
    return nh3.clean(
        value,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes=ALLOWED_URL_SCHEMES,
        clean_content_tags={"script", "style", "iframe"},
    )
