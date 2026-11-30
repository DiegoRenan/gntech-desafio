import json
import traceback
from datetime import UTC, datetime
from decimal import Decimal

import pytest
import requests

from weather.services.openweather import (
    URL,
    OpenWeatherError,
    fetch_weather,
    parse_weather,
)


def build_response(status_code, body):
    """Response real do requests, para o raise_for_status executar de verdade."""
    response = requests.Response()
    response.status_code = status_code
    # A URL de uma resposta real contém a chave e aparece na mensagem de erro.
    response.url = f"{URL}?appid=chave-falsa"
    response._content = json.dumps(body).encode()
    return response


def assert_key_not_leaked(error):
    """A chave não aparece na mensagem nem nas exceções encadeadas no traceback."""
    assert "chave-falsa" not in "".join(traceback.format_exception(error))


def test_parse_weather_returns_model_fields(payload):
    assert parse_weather(payload) == {
        "city_id": 6323121,
        "city_name": "Florianópolis",
        "country": "BR",
        "temperature": Decimal("23.06"),
        "humidity": Decimal("96.00"),
        "pressure": Decimal("1020.00"),
        "measured_at": datetime(2026, 11, 30, 13, 10, 5, tzinfo=UTC),
    }


def test_parse_weather_rounds_to_two_decimal_places(payload):
    payload["main"] = {"temp": -2.675, "humidity": 96.455, "pressure": 1020.004}

    data = parse_weather(payload)

    assert str(data["temperature"]) == "-2.68"
    assert str(data["humidity"]) == "96.46"
    assert str(data["pressure"]) == "1020.00"


@pytest.mark.parametrize(
    "main_values",
    [{"temp": None}, {"temp": "abc"}, {"humidity": float("nan")}],
)
def test_parse_weather_rejects_invalid_number(payload, main_values):
    payload["main"].update(main_values)

    with pytest.raises(OpenWeatherError):
        parse_weather(payload)


def test_parse_weather_rejects_out_of_range_timestamp(payload):
    payload["dt"] = 10**20

    with pytest.raises(OpenWeatherError):
        parse_weather(payload)


def test_parse_weather_rejects_null_section(payload):
    payload["sys"] = None

    with pytest.raises(OpenWeatherError, match="TypeError"):
        parse_weather(payload)


def test_parse_weather_rejects_empty_payload():
    # As aspas exigem o nome do campo: só "id" também casaria com "inválido".
    with pytest.raises(OpenWeatherError, match="'id'"):
        parse_weather({})


def test_fetch_weather_returns_payload(monkeypatch, settings, payload):
    settings.OPENWEATHER_API_KEY = "chave-falsa"
    calls = []

    def fake_get(url, params, timeout):
        calls.append((url, params, timeout))
        return build_response(200, payload)

    monkeypatch.setattr(requests, "get", fake_get)

    assert fetch_weather("Florianopolis,BR") == payload
    expected_params = {
        "q": "Florianopolis,BR",
        "appid": "chave-falsa",
        "units": "metric",
        "lang": "pt_br",
    }
    assert calls == [(URL, expected_params, 10)]


@pytest.mark.parametrize("status_code", [401, 404])
def test_fetch_weather_reports_http_error_without_leaking_key(
    monkeypatch, settings, status_code
):
    settings.OPENWEATHER_API_KEY = "chave-falsa"
    response = build_response(status_code, {"cod": status_code})
    monkeypatch.setattr(requests, "get", lambda url, params, timeout: response)

    with pytest.raises(OpenWeatherError, match=f"status {status_code}") as exc_info:
        fetch_weather("Florianopolis,BR")

    assert_key_not_leaked(exc_info.value)


def test_fetch_weather_requires_api_key(settings):
    settings.OPENWEATHER_API_KEY = ""

    # Se houvesse requisição, o bloqueio do conftest.py faria o teste falhar.
    with pytest.raises(OpenWeatherError, match="não está configurada"):
        fetch_weather("Florianopolis,BR")


def test_fetch_weather_rejects_non_json_response(monkeypatch):
    response = build_response(200, {})
    response._content = b"<html>erro</html>"
    monkeypatch.setattr(requests, "get", lambda url, params, timeout: response)

    with pytest.raises(OpenWeatherError, match="JSONDecodeError") as exc_info:
        fetch_weather("Florianopolis,BR")

    assert_key_not_leaked(exc_info.value)


def test_fetch_weather_reports_timeout_without_leaking_key(monkeypatch, settings):
    settings.OPENWEATHER_API_KEY = "chave-falsa"

    def fake_get(url, params, timeout):
        # Simula uma mensagem do requests que contém a chave.
        raise requests.Timeout(f"{url}?appid={params['appid']}")

    monkeypatch.setattr(requests, "get", fake_get)

    with pytest.raises(OpenWeatherError, match="Timeout") as exc_info:
        fetch_weather("Florianopolis,BR")

    assert_key_not_leaked(exc_info.value)
