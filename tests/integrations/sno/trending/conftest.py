"""Fresh synthetic input for every test. No network or WordPress account needed."""
import json
from pathlib import Path

import pytest

from dth_data.integrations.sno.schemas.trending import SNOTrendingResponse


@pytest.fixture
def trending_raw():
    path = Path(__file__).resolve().parents[3] / "fixtures" / "sno_trending.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def trending_response(trending_raw):
    return SNOTrendingResponse.model_validate(trending_raw)
