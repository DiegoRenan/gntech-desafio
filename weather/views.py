from rest_framework import viewsets

from weather.models import WeatherReading
from weather.serializers import WeatherReadingSerializer


class WeatherReadingViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = WeatherReading.objects.all()
    serializer_class = WeatherReadingSerializer
