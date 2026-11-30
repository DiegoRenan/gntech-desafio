from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DataError, IntegrityError
from django.utils import timezone

from weather.models import WeatherReading
from weather.services.cities import CITIES_FILE, CitiesFileError, load_cities
from weather.services.openweather import OpenWeatherError, fetch_weather, parse_weather


class Command(BaseCommand):
    help = "Coleta o clima das cidades listadas em cities.json na API da OpenWeather."

    def handle(self, *args, **options):
        # Falha uma vez, em vez de repetir o mesmo erro para cada cidade.
        if not settings.OPENWEATHER_API_KEY:
            raise CommandError("Defina a variável OPENWEATHER_API_KEY no arquivo .env.")

        try:
            cities = load_cities(CITIES_FILE)
        except CitiesFileError as error:
            raise CommandError(str(error)) from error

        failures = 0
        for city in cities:
            try:
                data = parse_weather(fetch_weather(city))
                city_id = data.pop("city_id")
                measured_at = data.pop("measured_at")
                reading, created = WeatherReading.objects.get_or_create(
                    city_id=city_id,
                    measured_at=measured_at,
                    defaults=data,
                )
            # Só erros do dado desta cidade: com o banco fora do ar, o comando aborta.
            except (OpenWeatherError, IntegrityError, DataError) as error:
                self.stderr.write(
                    self.style.ERROR(f"Erro ao coletar dados para {city}: {error}")
                )
                failures += 1
                continue

            status = "criada" if created else "já existia"
            # O banco guarda em UTC; a saída usa o fuso de TIME_ZONE.
            local_time = timezone.localtime(reading.measured_at)
            self.stdout.write(
                self.style.SUCCESS(
                    f"{status}: {reading.city_name} em {local_time:%d/%m/%Y %H:%M}"
                )
            )

        if failures:
            raise CommandError(f"Falha ao coletar dados de {failures} cidade(s).")
