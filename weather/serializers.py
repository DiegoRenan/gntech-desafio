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


class WeatherReadingFilterSerializer(serializers.Serializer):
    city = serializers.CharField(required=False)
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)

    def validate(self, attrs):
        start_date = attrs.get("start_date")
        end_date = attrs.get("end_date")

        if start_date and end_date and start_date > end_date:
            raise serializers.ValidationError(
                "start_date não pode ser maior que end_date."
            )

        return attrs
