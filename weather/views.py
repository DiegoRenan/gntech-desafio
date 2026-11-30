from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets

from weather.models import WeatherReading
from weather.serializers import WeatherReadingFilterSerializer, WeatherReadingSerializer


@extend_schema_view(list=extend_schema(parameters=[WeatherReadingFilterSerializer]))
class WeatherReadingViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = WeatherReading.objects.all()
    serializer_class = WeatherReadingSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        if self.action != "list":
            return queryset

        params = WeatherReadingFilterSerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        filters = params.validated_data

        if filters.get("city"):
            queryset = queryset.filter(city_name__iexact=filters["city"])
        if filters.get("start_date"):
            queryset = queryset.filter(measured_at__date__gte=filters["start_date"])
        if filters.get("end_date"):
            queryset = queryset.filter(measured_at__date__lte=filters["end_date"])

        return queryset
