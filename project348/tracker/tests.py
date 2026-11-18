from datetime import date

from django.test import TestCase
from django.urls import reverse

from .forms import SymptomEntryForm
from .models import Location, SymptomEntry, SymptomEntryTrigger, Trigger
from .views import current_user


class RequirementOneTests(TestCase):
    def setUp(self):
        self.location = Location.objects.create(name="Test City", latitude=1.0, longitude=2.0)
        self.pollen = Trigger.objects.create(name="Pollen", category="environmental")
        self.smoke = Trigger.objects.create(name="Smoke", category="environmental")
        self.stress = Trigger.objects.create(name="Stress", category="emotional")

    def post_data(self, triggers, severity=5):
        return {
            "entry_date": "2026-11-01",
            "location": self.location.pk,
            "symptom_type": "wheezing",
            "severity": severity,
            "notes": "test",
            "triggers": [t.pk for t in triggers],
        }

    def test_add_creates_entry_and_link_rows(self):
        response = self.client.post(
            reverse("tracker:entry_create"), self.post_data([self.pollen, self.smoke])
        )
        self.assertRedirects(response, reverse("tracker:entry_list"))
        entry = SymptomEntry.objects.get()
        self.assertEqual(entry.user, current_user())
        self.assertEqual(entry.entry_date, date(2026, 11, 1))
        self.assertEqual(SymptomEntryTrigger.objects.filter(entry=entry).count(), 2)

    def test_add_without_triggers_is_allowed(self):
        self.client.post(reverse("tracker:entry_create"), self.post_data([]))
        self.assertEqual(SymptomEntry.objects.count(), 1)
        self.assertEqual(SymptomEntryTrigger.objects.count(), 0)

    def test_severity_out_of_range_is_rejected(self):
        response = self.client.post(
            reverse("tracker:entry_create"), self.post_data([self.pollen], severity=11)
        )
        self.assertEqual(response.status_code, 200)  # form redisplayed with error
        self.assertEqual(SymptomEntry.objects.count(), 0)

    def test_edit_updates_entry_and_swaps_triggers(self):
        self.client.post(reverse("tracker:entry_create"), self.post_data([self.pollen, self.smoke]))
        entry = SymptomEntry.objects.get()

        response = self.client.post(
            reverse("tracker:entry_edit", args=[entry.pk]),
            self.post_data([self.smoke, self.stress], severity=9),
        )
        self.assertRedirects(response, reverse("tracker:entry_list"))

        entry.refresh_from_db()
        self.assertEqual(entry.severity, 9)
        self.assertEqual(
            set(entry.triggers.values_list("name", flat=True)), {"Smoke", "Stress"}
        )
        self.assertEqual(SymptomEntryTrigger.objects.filter(entry=entry).count(), 2)

    def test_edit_form_pre_ticks_existing_triggers(self):
        self.client.post(reverse("tracker:entry_create"), self.post_data([self.pollen]))
        entry = SymptomEntry.objects.get()
        response = self.client.get(reverse("tracker:entry_edit", args=[entry.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["form"].fields["triggers"].initial), [self.pollen])

    def test_delete_removes_entry_and_link_rows(self):
        self.client.post(reverse("tracker:entry_create"), self.post_data([self.pollen, self.smoke]))
        entry = SymptomEntry.objects.get()
        response = self.client.post(reverse("tracker:entry_delete", args=[entry.pk]))
        self.assertRedirects(response, reverse("tracker:entry_list"))
        self.assertEqual(SymptomEntry.objects.count(), 0)
        self.assertEqual(SymptomEntryTrigger.objects.count(), 0)
        self.assertEqual(Trigger.objects.count(), 3)  # triggers themselves are untouched

    def test_delete_page_asks_for_confirmation_first(self):
        self.client.post(reverse("tracker:entry_create"), self.post_data([]))
        entry = SymptomEntry.objects.get()
        response = self.client.get(reverse("tracker:entry_delete", args=[entry.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(SymptomEntry.objects.count(), 1)

    def test_list_page_shows_entries_and_triggers(self):
        self.client.post(reverse("tracker:entry_create"), self.post_data([self.pollen]))
        response = self.client.get(reverse("tracker:entry_list"))
        self.assertContains(response, "Test City")
        self.assertContains(response, "Pollen")

    def test_trigger_checkboxes_come_from_database(self):
        self.assertEqual(set(SymptomEntryForm().fields["triggers"].queryset), {self.pollen, self.smoke, self.stress})
        Trigger.objects.create(name="Mold", category="environmental")
        self.assertEqual(SymptomEntryForm().fields["triggers"].queryset.count(), 4)
        response = self.client.get(reverse("tracker:entry_create"))
        self.assertContains(response, "Mold")

    def test_location_dropdown_comes_from_database(self):
        response = self.client.get(reverse("tracker:entry_create"))
        self.assertContains(response, "Test City")
