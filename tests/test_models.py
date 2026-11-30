from datetime import UTC, datetime
from decimal import Decimal

import pytest
from django.db import IntegrityError

from weather.models import WeatherReading

pytestmark = pytest.mark.django_db


def test_database_rejects_duplicate_measurement():
    reading = {
        "city_id": 6323121,
        "city_name": "Florianópolis",
        "country": "BR",
        "temperature": Decimal("23.06"),
        "humidity": Decimal("96.00"),
        "pressure": Decimal("1020.00"),
        "measured_at": datetime(2026, 11, 30, 13, 10, 5, tzinfo=UTC),
    }
    WeatherReading.objects.create(**reading)

    # create() não consulta antes de gravar: quem barra é a constraint do banco.
    with pytest.raises(IntegrityError, match="unique_city_measured_at"):
        WeatherReading.objects.create(**reading)
