import json
from datetime import UTC, datetime
from decimal import Decimal
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from weather.management.commands import collect_weather
from weather.models import WeatherReading
from weather.services.openweather import OpenWeatherError

pytestmark = pytest.mark.django_db

FLORIPA = "Florianópolis,BR"


@pytest.fixture
def cities_file(tmp_path, monkeypatch):
    """Troca o cities.json do projeto por um arquivo temporário."""
    path = tmp_path / "cities.json"
    monkeypatch.setattr(collect_weather, "CITIES_FILE", path)

    def write(*names):
        cities = [{"name": name, "country": "BR"} for name in names]
        path.write_text(json.dumps({"cities": cities}), encoding="utf-8")

    return write


@pytest.fixture
def api(monkeypatch):
    """Simula a OpenWeather: associe a cada cidade um payload ou uma exceção."""
    responses = {}

    def fake_fetch(city):
        response = responses[city]
        if isinstance(response, Exception):
            raise response
        return response

    # O patch é feito onde a função é usada, pois o comando já a importou.
    monkeypatch.setattr(collect_weather, "fetch_weather", fake_fetch)
    return responses


def run_command():
    stdout = StringIO()
    call_command("collect_weather", stdout=stdout)
    return stdout.getvalue()


def test_collect_weather_saves_reading(cities_file, api, payload):
    cities_file("Florianópolis")
    api[FLORIPA] = payload

    output = run_command()

    reading = WeatherReading.objects.get()
    assert reading.city_id == 6323121
    assert reading.city_name == "Florianópolis"
    assert reading.country == "BR"
    assert reading.temperature == Decimal("23.06")
    assert reading.humidity == Decimal("96.00")
    assert reading.pressure == Decimal("1020.00")
    assert reading.measured_at == datetime(2026, 11, 30, 13, 10, 5, tzinfo=UTC)
    # 13:10 em UTC são 10:10 no fuso de São Paulo.
    assert "criada: Florianópolis em 30/11/2026 10:10" in output


def test_collect_weather_does_not_duplicate_measurement(cities_file, api, payload):
    cities_file("Florianópolis")
    api[FLORIPA] = payload

    run_command()
    output = run_command()

    assert WeatherReading.objects.count() == 1
    assert "já existia" in output


def test_collect_weather_saves_new_measurement(cities_file, api, payload):
    cities_file("Florianópolis")
    api[FLORIPA] = payload
    run_command()

    # Mesma cidade, medição feita dez minutos depois.
    api[FLORIPA] = {**payload, "dt": payload["dt"] + 600}
    run_command()

    assert WeatherReading.objects.count() == 2


def test_collect_weather_continues_after_failure(cities_file, api, payload):
    cities_file("Inexistente", "Florianópolis")
    api["Inexistente,BR"] = OpenWeatherError("status 404")
    api[FLORIPA] = payload
    stderr = StringIO()

    with pytest.raises(CommandError, match="1 cidade"):
        call_command("collect_weather", stdout=StringIO(), stderr=stderr)

    assert "Inexistente,BR" in stderr.getvalue()
    assert WeatherReading.objects.get().city_name == "Florianópolis"


@pytest.mark.parametrize(
    "main_values",
    [
        {"temp": None},  # rejeitado pelo parse_weather
        {"temp": 100000},  # não cabe na coluna
        {"humidity": 101},  # viola a constraint
        {"pressure": -1},  # viola a constraint
    ],
)
def test_collect_weather_continues_after_invalid_value(
    cities_file, api, payload, main_values
):
    cities_file("Inválida", "Florianópolis")
    api["Inválida,BR"] = {
        **payload,
        "id": 1,
        "main": {**payload["main"], **main_values},
    }
    api[FLORIPA] = payload
    stderr = StringIO()

    with pytest.raises(CommandError, match="1 cidade"):
        call_command("collect_weather", stdout=StringIO(), stderr=stderr)

    assert "Inválida,BR" in stderr.getvalue()
    assert WeatherReading.objects.get().city_name == "Florianópolis"


def test_collect_weather_requires_api_key(cities_file, api, settings):
    settings.OPENWEATHER_API_KEY = ""
    cities_file("Florianópolis")
    stderr = StringIO()

    with pytest.raises(CommandError, match="OPENWEATHER_API_KEY"):
        call_command("collect_weather", stderr=stderr)

    # Nenhum erro por cidade: o comando para antes de começar a coleta.
    assert stderr.getvalue() == ""


def test_collect_weather_rejects_missing_cities_file(cities_file, api):
    # A fixture aponta para um arquivo que este teste não cria.
    with pytest.raises(CommandError, match="arquivo de cidades"):
        run_command()

    assert not WeatherReading.objects.exists()
