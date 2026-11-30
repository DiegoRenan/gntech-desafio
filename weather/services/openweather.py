from datetime import UTC, datetime

import requests
from django.conf import settings

URL = "https://api.openweathermap.org/data/2.5/weather"


class OpenWeatherError(Exception):
    """Falha ao obter ou interpretar dados da API do OpenWeather."""


def fetch_weather(city: str) -> dict:
    """Obtém dados climáticos da API do OpenWeather para uma cidade específica.

    Args:
        city (str): Nome da cidade.

    Returns:
        dict: Dados climáticos retornados pela API do OpenWeather.

    Raises:
        OpenWeatherError: Se houver falha na requisição ou na interpretação dos dados.
    """
    if not settings.OPENWEATHER_API_KEY:
        raise OpenWeatherError("A chave da API da OpenWeather não está configurada.")

    params = {
        "q": city,
        "appid": settings.OPENWEATHER_API_KEY,
        "units": "metric",
        "lang": "pt_br",
    }
    try:
        response = requests.get(URL, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        status = error.response.status_code if error.response is not None else None
        raise OpenWeatherError(
            f"Falha ao obter dados da OpenWeather "
            f"({type(error).__name__}, (status {status})"
        ) from None


def parse_weather(payload: dict) -> dict:
    """Interpreta os dados retornados pela API do OpenWeather.

    Args:
        payload (dict): Dados retornados pela API do OpenWeather.

    Returns:
        dict: Dados climáticos interpretados.

    Raises:
        OpenWeatherError: Se houver falha na interpretação dos dados.
    """
    try:
        city_id = payload["id"]
        city_name = payload["name"]
        country = payload["sys"]["country"]
        temperature = payload["main"]["temp"]
        humidity = payload["main"]["humidity"]
        pressure = payload["main"]["pressure"]
        measured_at = datetime.fromtimestamp(payload["dt"], tz=UTC)

        return {
            "city_id": city_id,
            "city_name": city_name,
            "country": country,
            "temperature": temperature,
            "humidity": humidity,
            "pressure": pressure,
            "measured_at": measured_at,
        }
    except (KeyError, TypeError, ValueError) as error:
        raise OpenWeatherError(
            f"Resposta inesperada da OpenWeather: {error!r}"
        ) from None
