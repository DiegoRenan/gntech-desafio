from django.core.management.base import BaseCommand, CommandError
from django.db import DataError, IntegrityError

from weather.models import WeatherReading
from weather.services.cities import CITIES, CitiesFileError, load_cities
from weather.services.openweather import OpenWeatherError, fetch_weather, parse_weather

CITIES_FILE = CITIES / "cities.json"


class Command(BaseCommand):
    help = "Coleta o clima das cidades listadas em cities.json na API da OpenWeather."

    def handle(self, *args, **options):
        try:
            cities = load_cities(CITIES_FILE)
        except CitiesFileError as error:
            raise CommandError(str(error)) from error

        failures = 0
        for city in cities:
            try:
                data = parse_weather(fetch_weather(city))
                reading, created = WeatherReading.objects.get_or_create(
                    city_id=data.pop("city_id"),
                    measured_at=data.pop("measured_at"),
                    defaults=data,
                )
            # Só erros do dado desta cidade: com o banco fora do ar, o comando aborta.
            except (OpenWeatherError, IntegrityError, DataError) as error:
                self.stderr.write(
                    self.style.ERROR(f"Erro ao coletar dados para {city}: {error}")
                )
                failures += 1
                continue

            status = "Criado" if created else "já existente"
            self.stdout.write(
                self.style.SUCCESS(
                    f"{status}: {reading.city_name} em {reading.measured_at}"
                )
            )

        if failures:
            raise CommandError(f"Falha ao coletar dados para {failures} cidades.")
