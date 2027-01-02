import json
from pathlib import Path

import pytest

from dth_data.integrations.sno.schemas.articles import SNOArticle


@pytest.fixture
def sno_article_raw() -> dict:
    path = Path(__file__).parent / "fixtures" / "sno_article.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def sno_article(sno_article_raw: dict) -> SNOArticle:
    return SNOArticle.model_validate(sno_article_raw)