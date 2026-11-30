import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
import requests

from weather.services.openweather import (
    OpenWeatherError,
    fetch_weather,
    parse_weather,
)

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def payload():
    """Resposta real da OpenWeather para Florianópolis."""
    content = (FIXTURES / "openweather_florianopolis.json").read_text(encoding="utf-8")
    return json.loads(content)


def test_parse_weather_returns_model_fields(payload):
    assert parse_weather(payload) == {
        "city_id": 6323121,
        "city_name": "Florianópolis",
        "country": "BR",
        "temperature": 23.06,
        "humidity": 96,
        "pressure": 1020,
        "measured_at": datetime(2026, 11, 30, 13, 10, 5, tzinfo=UTC),
    }


def test_parse_weather_rejects_empty_payload():
    with pytest.raises(OpenWeatherError, match="id"):
        parse_weather({})


def test_fetch_weather_reports_timeout_without_leaking_key(monkeypatch, settings):
    settings.OPENWEATHER_API_KEY = "chave-falsa"

    def fake_get(url, params, timeout):
        # Simula uma mensagem do requests que contém a chave.
        raise requests.Timeout(f"{url}?appid={params['appid']}")

    monkeypatch.setattr(requests, "get", fake_get)

    with pytest.raises(OpenWeatherError, match="Timeout") as exc_info:
        fetch_weather("Florianopolis,BR")

    assert "chave-falsa" not in str(exc_info.value)
    # "from None": a exceção original não aparece no traceback.
    assert exc_info.value.__suppress_context__
