from rest_framework import serializers

from weather.models import WeatherReading


class WeatherReadingSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeatherReading
        fields = [
            "id",
            "city_id",
            "city_name",
            "country",
            "temperature",
            "humidity",
            "pressure",
            "measured_at",
            "collected_at",
        ]
