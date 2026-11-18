from django import forms

from .models import Location, SymptomEntry, Trigger


class SymptomEntryForm(forms.ModelForm):
    # The trigger checkboxes are built from the Trigger table every time the
    # form is created, so nothing is hard-coded. Add a row to Trigger and a new
    # checkbox appears automatically.
    triggers = forms.ModelMultipleChoiceField(
        queryset=Trigger.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )

    class Meta:
        model = SymptomEntry
        # "location" is a foreign key, so Django renders it as a drop-down
        # filled from the Location table.
        fields = ["entry_date", "location", "symptom_type", "severity", "notes"]
        widgets = {
            "entry_date": forms.DateInput(attrs={"type": "date"}),
            "severity": forms.NumberInput(attrs={"min": 1, "max": 10}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # When editing, pre-tick the triggers this entry already has.
        if self.instance.pk:
            self.fields["triggers"].initial = self.instance.triggers.all()


class ReportFilterForm(forms.Form):
    """Filters for the Requirement 2 report. Every field is optional; a blank
    field means "don't filter on this"."""

    start_date = forms.DateField(
        required=False, label="From date", widget=forms.DateInput(attrs={"type": "date"})
    )
    end_date = forms.DateField(
        required=False, label="To date", widget=forms.DateInput(attrs={"type": "date"})
    )
    # Both drop-downs are filled from the database (Trigger and Location tables).
    trigger = forms.ModelChoiceField(
        queryset=Trigger.objects.all(), required=False, empty_label="Any trigger"
    )
    location = forms.ModelChoiceField(
        queryset=Location.objects.all(), required=False, empty_label="Any location"
    )
    min_severity = forms.IntegerField(
        required=False,
        min_value=1,
        max_value=10,
        label="Min severity",
        widget=forms.NumberInput(attrs={"min": 1, "max": 10}),
    )
    max_severity = forms.IntegerField(
        required=False,
        min_value=1,
        max_value=10,
        label="Max severity",
        widget=forms.NumberInput(attrs={"min": 1, "max": 10}),
    )

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_date"), cleaned.get("end_date")
        low, high = cleaned.get("min_severity"), cleaned.get("max_severity")
        if start and end and start > end:
            raise forms.ValidationError("The 'From date' must not be after the 'To date'.")
        if low is not None and high is not None and low > high:
            raise forms.ValidationError("Min severity must not be greater than max severity.")
        return cleaned
