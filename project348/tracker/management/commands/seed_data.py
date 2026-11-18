from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from tracker.models import InhalerUse, Location, SymptomEntry, Trigger

LOCATIONS = [
    ("West Lafayette, IN", 40.4259, -86.9081),
    ("Indianapolis, IN", 39.7684, -86.1581),
    ("Chicago, IL", 41.8781, -87.6298),
]

TRIGGERS = [
    ("Pollen", "environmental"),
    ("Smoke", "environmental"),
    ("Mold", "environmental"),
    ("Dust", "environmental"),
    ("Cold air", "weather"),
    ("High humidity", "weather"),
    ("Exercise", "activity"),
    ("Stress", "emotional"),
]

# (days ago, location, symptom, severity, [triggers], notes)
ENTRIES = [
    (2, "West Lafayette, IN", "wheezing", 7, ["Pollen", "Exercise"], "Wheezy after a run outside"),
    (4, "West Lafayette, IN", "cough", 3, ["Dust"], "Dry cough in the library"),
    (6, "West Lafayette, IN", "shortness_of_breath", 6, ["Smoke"], "Smoky air from nearby fire"),
    (8, "Indianapolis, IN", "wheezing", 5, ["Cold air"], ""),
    (10, "West Lafayette, IN", "chest_tightness", 4, ["Stress"], "Exam week"),
    (13, "West Lafayette, IN", "wheezing", 8, ["Pollen", "High humidity"], "Needed inhaler twice"),
    (15, "Chicago, IL", "cough", 2, ["Cold air"], ""),
    (18, "West Lafayette, IN", "shortness_of_breath", 5, ["Exercise"], "Stairs and a fast walk"),
    (21, "West Lafayette, IN", "wheezing", 6, ["Mold", "High humidity"], "Damp basement"),
    (24, "Indianapolis, IN", "chest_tightness", 3, ["Stress"], ""),
    (27, "West Lafayette, IN", "cough", 4, ["Pollen"], ""),
    (30, "West Lafayette, IN", "wheezing", 9, ["Smoke", "Exercise"], "Bad day"),
    (34, "West Lafayette, IN", "shortness_of_breath", 3, [], "Not sure of the cause"),
    (38, "Chicago, IL", "wheezing", 5, ["Dust", "Cold air"], ""),
]

INHALER_USES = [(2, 2), (6, 1), (13, 2), (30, 3), (21, 1)]  # (days ago, puffs)


class Command(BaseCommand):
    help = "Create the demo user, locations, triggers and sample symptom entries."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete the demo user's existing entries and inhaler uses first.",
        )

    def handle(self, *args, **options):
        user, _ = get_user_model().objects.get_or_create(username="demo")

        locations = {}
        for name, lat, lon in LOCATIONS:
            locations[name], _ = Location.objects.get_or_create(
                name=name, defaults={"latitude": lat, "longitude": lon}
            )

        triggers = {}
        for name, category in TRIGGERS:
            triggers[name], _ = Trigger.objects.get_or_create(
                name=name, defaults={"category": category}
            )

        if options["reset"]:
            SymptomEntry.objects.filter(user=user).delete()
            InhalerUse.objects.filter(user=user).delete()

        if SymptomEntry.objects.filter(user=user).exists():
            self.stdout.write("Entries already exist - skipping (use --reset to recreate).")
            return

        today = timezone.localdate()
        for days_ago, place, symptom, severity, trigger_names, notes in ENTRIES:
            entry = SymptomEntry.objects.create(
                user=user,
                location=locations[place],
                entry_date=today - timedelta(days=days_ago),
                symptom_type=symptom,
                severity=severity,
                notes=notes,
            )
            entry.triggers.set([triggers[name] for name in trigger_names])

        now = timezone.now()
        for days_ago, puffs in INHALER_USES:
            InhalerUse.objects.create(
                user=user, used_at=now - timedelta(days=days_ago), puffs=puffs
            )

        self.stdout.write(self.style.SUCCESS("Seeded demo data."))
