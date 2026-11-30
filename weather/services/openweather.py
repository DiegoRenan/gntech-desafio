from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

import requests
from django.conf import settings

URL = "https://api.openweathermap.org/data/2.5/weather"
TWO_PLACES = Decimal("0.01")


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
            f"({type(error).__name__}, status {status})"
        ) from None


def _to_decimal(value) -> Decimal:
    """Converte para Decimal com duas casas, arredondando a metade para cima."""
    # Passa por str para não herdar a imprecisão binária do float.
    number = Decimal(str(value))
    if not number.is_finite():
        raise ValueError(f"valor numérico inválido: {value!r}")
    return number.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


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
        city_id = int(payload["id"])
        city_name = payload["name"]
        country = payload["sys"]["country"]
        temperature = _to_decimal(payload["main"]["temp"])
        humidity = _to_decimal(payload["main"]["humidity"])
        pressure = _to_decimal(payload["main"]["pressure"])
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
    # ArithmeticError cobre o Decimal inválido e o timestamp fora do intervalo.
    except (KeyError, TypeError, ValueError, ArithmeticError, OSError) as error:
        raise OpenWeatherError(
            f"Resposta inesperada da OpenWeather: {error!r}"
        ) from error
