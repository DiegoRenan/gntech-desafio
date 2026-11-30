from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from weather.models import WeatherReading

pytestmark = pytest.mark.django_db

URL = "/api/weather-readings/"
CUIABA_ID = 3465038
TERESINA_ID = 3386496


@pytest.fixture
def create_reading():
    """Cria uma leitura de Cuiabá; informe apenas os campos que mudam."""

    def create(**changes):
        data = {
            "city_id": CUIABA_ID,
            "city_name": "Cuiabá",
            "country": "BR",
            "temperature": Decimal("33.96"),
            "humidity": Decimal("59.00"),
            "pressure": Decimal("1011.00"),
            "measured_at": datetime(2026, 11, 30, 18, 0, tzinfo=UTC),
        }
        return WeatherReading.objects.create(**{**data, **changes})

    return create


def result_ids(response):
    return [item["id"] for item in response.json()["results"]]


def test_list_returns_reading_fields(client, create_reading):
    reading = create_reading()

    response = client.get(URL)

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    item = body["results"][0]
    assert item.pop("collected_at")
    assert item == {
        "id": reading.id,
        "city_id": CUIABA_ID,
        "city_name": "Cuiabá",
        "country": "BR",
        # Números, e não texto, e horário no fuso de São Paulo.
        "temperature": 33.96,
        "humidity": 59.0,
        "pressure": 1011.0,
        "measured_at": "2026-11-30T15:00:00-03:00",
    }


def test_list_is_empty_without_readings(client):
    response = client.get(URL)

    assert response.status_code == 200
    assert response.json()["results"] == []


def test_list_orders_by_city_and_newest_first(client, create_reading):
    older = create_reading()
    newer = create_reading(measured_at=datetime(2026, 11, 30, 19, 0, tzinfo=UTC))
    teresina = create_reading(city_id=TERESINA_ID, city_name="Teresina")

    response = client.get(URL)

    assert result_ids(response) == [teresina.id, newer.id, older.id]


def test_list_is_paginated(client, create_reading):
    start = datetime(2026, 11, 30, 0, 0, tzinfo=UTC)
    for minute in range(21):
        create_reading(measured_at=start + timedelta(minutes=minute))

    first = client.get(URL).json()
    second = client.get(URL, {"page": 2}).json()

    assert first["count"] == 21
    assert len(first["results"]) == 20
    assert first["next"].endswith("?page=2")
    assert len(second["results"]) == 1
    assert second["next"] is None
    assert client.get(URL, {"page": 3}).status_code == 404


def test_detail_returns_one_reading(client, create_reading):
    reading = create_reading()

    response = client.get(f"{URL}{reading.id}/")

    assert response.status_code == 200
    assert response.json()["id"] == reading.id


def test_detail_returns_404_for_unknown_reading(client):
    assert client.get(f"{URL}999999/").status_code == 404


def test_detail_ignores_list_filters(client, create_reading):
    reading = create_reading()

    response = client.get(f"{URL}{reading.id}/", {"start_date": "invalida"})

    assert response.status_code == 200


@pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
def test_api_is_read_only(client, create_reading, method):
    reading = create_reading()
    url = URL if method == "post" else f"{URL}{reading.id}/"

    response = getattr(client, method)(url)

    assert response.status_code == 405
    assert WeatherReading.objects.count() == 1


@pytest.mark.parametrize("city", ["Cuiabá", "cuiabá", "CUIABÁ", " Cuiabá "])
def test_filter_by_city_ignores_case_and_outer_spaces(client, create_reading, city):
    cuiaba = create_reading()
    create_reading(city_id=TERESINA_ID, city_name="Teresina")

    response = client.get(URL, {"city": city})

    assert result_ids(response) == [cuiaba.id]


def test_filter_by_unknown_city_returns_empty_list(client, create_reading):
    create_reading()

    response = client.get(URL, {"city": "Inexistente"})

    assert response.status_code == 200
    assert response.json()["results"] == []


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"start_date": "2026-11-30"}, {"início", "fim", "depois"}),
        ({"end_date": "2026-11-30"}, {"antes", "início", "fim"}),
        ({"start_date": "2026-11-30", "end_date": "2026-11-30"}, {"início", "fim"}),
    ],
)
def test_filter_by_period_uses_local_days(client, create_reading, params, expected):
    # Horários em UTC; em São Paulo (UTC-3) o dia 30 vai das 03:00 às 02:59 UTC.
    moments = {
        "antes": datetime(2026, 11, 30, 2, 30, tzinfo=UTC),  # 29/11 23:30
        "início": datetime(2026, 11, 30, 3, 30, tzinfo=UTC),  # 30/11 00:30
        "fim": datetime(2026, 12, 1, 2, 30, tzinfo=UTC),  # 30/11 23:30
        "depois": datetime(2026, 12, 1, 3, 30, tzinfo=UTC),  # 01/12 00:30
    }
    ids = {name: create_reading(measured_at=at).id for name, at in moments.items()}

    response = client.get(URL, params)

    assert set(result_ids(response)) == {ids[name] for name in expected}


def test_filters_can_be_combined(client, create_reading):
    expected = create_reading()
    create_reading(measured_at=datetime(2026, 11, 28, 18, 0, tzinfo=UTC))
    create_reading(city_id=TERESINA_ID, city_name="Teresina")

    response = client.get(URL, {"city": "Cuiabá", "start_date": "2026-11-30"})

    assert result_ids(response) == [expected.id]


def test_empty_filters_are_ignored(client, create_reading):
    reading = create_reading()

    response = client.get(f"{URL}?city=&start_date=&end_date=")

    assert result_ids(response) == [reading.id]


@pytest.mark.parametrize(
    ("params", "error_field"),
    [
        ({"start_date": "30/11/2026"}, "start_date"),
        ({"end_date": "2026-02-30"}, "end_date"),
        ({"start_date": "abc"}, "start_date"),
        (
            {"start_date": "2026-12-01", "end_date": "2026-11-30"},
            "non_field_errors",
        ),
    ],
)
def test_invalid_filters_return_400(client, params, error_field):
    response = client.get(URL, params)

    assert response.status_code == 400
    assert error_field in response.json()


def test_schema_documents_public_list_filters(client):
    schema = client.get("/api/schema/", {"format": "json"}).json()

    parameters = schema["paths"][URL]["get"]["parameters"]
    names = {parameter["name"] for parameter in parameters}
    assert names == {"city", "start_date", "end_date", "page"}
    # Sem esquemas de autenticação, o Swagger não pede login.
    assert "securitySchemes" not in schema["components"]
