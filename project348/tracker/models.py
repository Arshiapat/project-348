from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Location(models.Model):
    """A place the user can log symptoms at. Latitude/longitude are used later
    to ask the Open-Meteo air quality API about that place."""

    name = models.CharField(max_length=100, unique=True)
    latitude = models.FloatField()
    longitude = models.FloatField()

    def __str__(self):
        return self.name


class Trigger(models.Model):
    """Something that can set off symptoms (pollen, smoke, exercise, stress...)."""

    CATEGORY_CHOICES = [
        ("environmental", "Environmental"),
        ("weather", "Weather"),
        ("activity", "Activity"),
        ("emotional", "Emotional"),
    ]

    name = models.CharField(max_length=50, unique=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)

    class Meta:
        ordering = ["category", "name"]
        # Supports the query that fills the Triggers buttons and the report's
        # Trigger drop-down: all triggers sorted by category, then name.
        indexes = [
            models.Index(fields=["category", "name"], name="trigger_order_idx"),
        ]

    def __str__(self):
        return self.name


class SymptomEntry(models.Model):
    """MAIN TABLE for Requirement 1: one logged symptom episode."""

    SYMPTOM_CHOICES = [
        ("wheezing", "Wheezing"),
        ("cough", "Cough"),
        ("shortness_of_breath", "Shortness of breath"),
        ("chest_tightness", "Chest tightness"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="symptom_entries"
    )
    location = models.ForeignKey(
        Location, on_delete=models.PROTECT, related_name="symptom_entries"
    )
    entry_date = models.DateField()
    symptom_type = models.CharField(max_length=30, choices=SYMPTOM_CHOICES)
    severity = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="1 = very mild, 10 = severe",
    )
    notes = models.TextField(blank=True)

    # Many-to-many through the explicit link table below.
    triggers = models.ManyToManyField(
        Trigger, through="SymptomEntryTrigger", related_name="symptom_entries", blank=True
    )

    class Meta:
        ordering = ["-entry_date", "-id"]
        # Speeds up the entry list and the report's date range: both filter by
        # user and entry_date and sort by entry_date.
        indexes = [
            models.Index(fields=["user", "entry_date"], name="date_range_idx"),
        ]

    def __str__(self):
        return f"{self.entry_date} {self.get_symptom_type_display()} ({self.severity}/10)"


class SymptomEntryTrigger(models.Model):
    """LINK TABLE (supporting table for Requirement 1): one row per
    (entry, trigger) pair. Deleting an entry deletes its link rows."""

    entry = models.ForeignKey(SymptomEntry, on_delete=models.CASCADE)
    trigger = models.ForeignKey(Trigger, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["entry", "trigger"], name="unique_entry_trigger"
            )
        ]

    def __str__(self):
        return f"entry {self.entry_id} - {self.trigger}"


class InhalerUse(models.Model):
    """Each time the user used their inhaler."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="inhaler_uses"
    )
    used_at = models.DateTimeField()
    puffs = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["-used_at"]

    def __str__(self):
        return f"{self.used_at:%Y-%m-%d %H:%M} ({self.puffs} puffs)"


class AirQualityReading(models.Model):
    """One day of air quality for one location. Filled from the Open-Meteo API
    later and cached here so reports don't depend on a live API call."""

    location = models.ForeignKey(
        Location, on_delete=models.CASCADE, related_name="air_quality_readings"
    )
    reading_date = models.DateField()
    pm2_5 = models.FloatField(null=True, blank=True)
    pm10 = models.FloatField(null=True, blank=True)
    ozone = models.FloatField(null=True, blank=True)
    no2 = models.FloatField(null=True, blank=True)
    us_aqi = models.IntegerField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["location", "reading_date"], name="unique_location_date_reading"
            )
        ]
        ordering = ["-reading_date"]

    def __str__(self):
        return f"{self.location} {self.reading_date}"