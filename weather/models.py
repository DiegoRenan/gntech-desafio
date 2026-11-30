from django.db import models


class WeatherReading(models.Model):
    city_id = models.PositiveIntegerField()
    city_name = models.CharField(max_length=100)
    country = models.CharField(max_length=2)
    temperature = models.DecimalField(
        max_digits=5, decimal_places=2, help_text="Temperatura em °C"
    )
    humidity = models.DecimalField(
        max_digits=5, decimal_places=2, help_text="Umidade relativa em %"
    )
    pressure = models.DecimalField(
        max_digits=6, decimal_places=2, help_text="Pressão atmosférica em hPa"
    )
    measured_at = models.DateTimeField()
    collected_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["city_id", "-measured_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["city_id", "measured_at"], name="unique_city_measured_at"
            ),
            models.CheckConstraint(
                condition=models.Q(humidity__lte=100), name="humidity_lte_100"
            ),
            # DecimalField aceita negativos; estas regras mantêm a proteção.
            models.CheckConstraint(
                condition=models.Q(humidity__gte=0), name="humidity_gte_0"
            ),
            models.CheckConstraint(
                condition=models.Q(pressure__gte=0), name="pressure_gte_0"
            ),
        ]

    def __str__(self):
        return f"{self.city_name}/{self.country} em {self.measured_at}"
