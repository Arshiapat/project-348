from django import forms

from .models import SymptomEntry, Trigger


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
