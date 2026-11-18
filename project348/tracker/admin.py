from django.contrib import admin

from .models import (
    AirQualityReading,
    InhalerUse,
    Location,
    SymptomEntry,
    SymptomEntryTrigger,
    Trigger,
)

admin.site.register(Location)
admin.site.register(Trigger)
admin.site.register(SymptomEntry)
admin.site.register(SymptomEntryTrigger)
admin.site.register(InhalerUse)
admin.site.register(AirQualityReading)
