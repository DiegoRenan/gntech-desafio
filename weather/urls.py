from rest_framework.routers import DefaultRouter

from weather.views import WeatherReadingViewSet

router = DefaultRouter()
router.register("weather-readings", WeatherReadingViewSet)

urlpatterns = router.urls
