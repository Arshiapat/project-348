from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import SymptomEntryForm
from .models import SymptomEntry

# No login for Stage 2: every entry belongs to one seeded user.
DEMO_USERNAME = "demo"


def current_user():
    user, _ = get_user_model().objects.get_or_create(username=DEMO_USERNAME)
    return user


def entry_list(request):
    """Shows the logged entries. select_related/prefetch_related fetch the
    location and triggers in a few queries instead of one per row."""
    entries = (
        SymptomEntry.objects.filter(user=current_user())
        .select_related("location")
        .prefetch_related("triggers")
    )
    return render(request, "tracker/entry_list.html", {"entries": entries})


def entry_create(request):
    """INSERT: add one row to SymptomEntry plus one SymptomEntryTrigger row
    per ticked trigger."""
    if request.method == "POST":
        form = SymptomEntryForm(request.POST)
        if form.is_valid():
            # atomic: either the entry AND its trigger rows are saved, or neither.
            with transaction.atomic():
                entry = form.save(commit=False)
                entry.user = current_user()
                entry.save()
                entry.triggers.set(form.cleaned_data["triggers"])
            messages.success(request, "Entry added.")
            return redirect("tracker:entry_list")
    else:
        form = SymptomEntryForm()
    return render(request, "tracker/entry_form.html", {"form": form, "title": "Add entry"})


def entry_edit(request, pk):
    """UPDATE: change the SymptomEntry row, and add/remove SymptomEntryTrigger
    rows so they match the checkboxes."""
    entry = get_object_or_404(SymptomEntry, pk=pk, user=current_user())
    if request.method == "POST":
        form = SymptomEntryForm(request.POST, instance=entry)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                # set() compares with the current rows, inserting the new
                # pairs and deleting the unticked ones.
                entry.triggers.set(form.cleaned_data["triggers"])
            messages.success(request, "Entry updated.")
            return redirect("tracker:entry_list")
    else:
        form = SymptomEntryForm(instance=entry)
    return render(request, "tracker/entry_form.html", {"form": form, "title": "Edit entry"})


def entry_delete(request, pk):
    """DELETE: removes the SymptomEntry row; its SymptomEntryTrigger rows go
    with it (on_delete=CASCADE)."""
    entry = get_object_or_404(SymptomEntry, pk=pk, user=current_user())
    if request.method == "POST":
        entry.delete()
        messages.success(request, "Entry deleted.")
        return redirect("tracker:entry_list")
    return render(request, "tracker/entry_confirm_delete.html", {"entry": entry})
