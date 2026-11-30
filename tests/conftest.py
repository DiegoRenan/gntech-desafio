import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def payload():
    """Resposta real da OpenWeather para Florianópolis."""
    content = (FIXTURES / "openweather_florianopolis.json").read_text(encoding="utf-8")
    return json.loads(content)
