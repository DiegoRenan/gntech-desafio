import pytest

from weather.services.openweather import OpenWeatherError, parse_weather


def test_parse_weather_rejects_empty_payload():
    with pytest.raises(OpenWeatherError, match="id"):
        parse_weather({})
