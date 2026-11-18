from datetime import date

from django.contrib.auth import get_user_model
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


class RequirementTwoTests(TestCase):
    """Report with filters. Test data (user is the seeded demo user):
        d1 2026-10-01  Lafayette  sev 2  [Pollen]
        d2 2026-10-10  Lafayette  sev 4  [Pollen, Smoke]
        d3 2026-10-20  Chicago    sev 6  [Smoke]
        d4 2026-11-01  Chicago    sev 8  []
    """

    def setUp(self):
        self.lafayette = Location.objects.create(name="Lafayette", latitude=1, longitude=1)
        self.chicago = Location.objects.create(name="Chicago", latitude=2, longitude=2)
        self.pollen = Trigger.objects.create(name="Pollen", category="environmental")
        self.smoke = Trigger.objects.create(name="Smoke", category="environmental")
        self.url = reverse("tracker:report")
        user = current_user()
        rows = [
            (date(2026, 10, 1), self.lafayette, 2, [self.pollen]),
            (date(2026, 10, 10), self.lafayette, 4, [self.pollen, self.smoke]),
            (date(2026, 10, 20), self.chicago, 6, [self.smoke]),
            (date(2026, 11, 1), self.chicago, 8, []),
        ]
        for when, place, severity, triggers in rows:
            entry = SymptomEntry.objects.create(
                user=user, location=place, entry_date=when,
                symptom_type="wheezing", severity=severity,
            )
            entry.triggers.set(triggers)

    def stats(self, **params):
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        return response, response.context["stats"]

    def test_no_filters_shows_everything(self):
        _, stats = self.stats()
        self.assertEqual(stats["total"], 4)
        self.assertEqual(stats["avg_severity"], 5.0)
        self.assertEqual(stats["min_severity"], 2)
        self.assertEqual(stats["max_severity"], 8)

    def test_blank_submitted_form_also_shows_everything(self):
        _, stats = self.stats(start_date="", end_date="", trigger="", location="",
                              min_severity="", max_severity="")
        self.assertEqual(stats["total"], 4)

    def test_date_range_is_inclusive(self):
        _, stats = self.stats(start_date="2026-10-10", end_date="2026-10-20")
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["avg_severity"], 5.0)

    def test_start_date_only(self):
        _, stats = self.stats(start_date="2026-10-20")
        self.assertEqual(stats["total"], 2)

    def test_trigger_filter(self):
        response, stats = self.stats(trigger=self.smoke.pk)
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["avg_severity"], 5.0)
        # co-occurring triggers are still counted for the matched entries
        counts = {row["trigger__name"]: row["entries"] for row in response.context["trigger_counts"]}
        self.assertEqual(counts, {"Smoke": 2, "Pollen": 1})

    def test_location_filter(self):
        _, stats = self.stats(location=self.chicago.pk)
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["max_severity"], 8)

    def test_severity_range(self):
        _, stats = self.stats(min_severity=4, max_severity=6)
        self.assertEqual(stats["total"], 2)

    def test_filters_combine(self):
        _, stats = self.stats(trigger=self.pollen.pk, location=self.lafayette.pk,
                              start_date="2026-10-05", min_severity=3)
        self.assertEqual(stats["total"], 1)
        self.assertEqual(stats["avg_severity"], 4.0)

    def test_no_matches_shows_empty_report(self):
        response, stats = self.stats(min_severity=9)
        self.assertEqual(stats["total"], 0)
        self.assertIsNone(stats["avg_severity"])
        self.assertContains(response, "No entries match these filters.")

    def test_entry_with_two_triggers_is_not_double_counted(self):
        # filtering by one trigger must not duplicate rows that have other triggers
        response, stats = self.stats(trigger=self.pollen.pk)
        self.assertEqual(stats["total"], 2)
        self.assertEqual(len(response.context["entries"]), 2)

    def test_other_users_entries_are_excluded(self):
        other = get_user_model().objects.create(username="someone_else")
        SymptomEntry.objects.create(
            user=other, location=self.chicago, entry_date=date(2026, 10, 5),
            symptom_type="cough", severity=10,
        )
        _, stats = self.stats()
        self.assertEqual(stats["total"], 4)

    def test_invalid_ranges_show_errors_not_a_report(self):
        response = self.client.get(self.url, {"start_date": "2026-11-01", "end_date": "2026-10-01"})
        self.assertFalse(response.context["filters_ok"])
        self.assertContains(response, "must not be after")
        response = self.client.get(self.url, {"min_severity": 8, "max_severity": 3})
        self.assertFalse(response.context["filters_ok"])
        response = self.client.get(self.url, {"min_severity": 11})
        self.assertFalse(response.context["filters_ok"])

    def test_dropdowns_come_from_database(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Lafayette")
        self.assertContains(response, "Smoke")
        Trigger.objects.create(name="Mold", category="environmental")
        Location.objects.create(name="Gary", latitude=3, longitude=3)
        response = self.client.get(self.url)
        self.assertContains(response, "Mold")
        self.assertContains(response, "Gary")

    def test_report_changes_after_data_changes(self):
        """The demo scenario: run a report, change data, run the same report."""
        params = {"trigger": self.pollen.pk}
        _, before = self.stats(**params)
        self.assertEqual((before["total"], before["avg_severity"]), (2, 3.0))

        # add a Pollen entry through the real Requirement 1 page
        self.client.post(reverse("tracker:entry_create"), {
            "entry_date": "2026-11-10", "location": self.lafayette.pk,
            "symptom_type": "cough", "severity": 9, "notes": "", "triggers": [self.pollen.pk],
        })
        _, after_add = self.stats(**params)
        self.assertEqual((after_add["total"], after_add["avg_severity"]), (3, 5.0))

        # delete one of the original Pollen entries
        victim = SymptomEntry.objects.get(entry_date=date(2026, 10, 1))
        self.client.post(reverse("tracker:entry_delete", args=[victim.pk]))
        _, after_delete = self.stats(**params)
        self.assertEqual((after_delete["total"], after_delete["avg_severity"]), (2, 6.5))
