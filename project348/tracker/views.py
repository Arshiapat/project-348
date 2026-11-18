from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Avg, Count, Max, Min
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ReportFilterForm, SymptomEntryForm
from .models import SymptomEntry, SymptomEntryTrigger

# No login for Stage 2: every entry belongs to one seeded user.
DEMO_USERNAME = "demo"


def current_user():
    user, _ = get_user_model().objects.get_or_create(username=DEMO_USERNAME)
    return user


# ---------------------------------------------------------------------------
# Requirement 1: add / edit / delete symptom entries
# ---------------------------------------------------------------------------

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
            messages.success(request, "Changes saved.")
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


# ---------------------------------------------------------------------------
# Requirement 2: filtered report
# ---------------------------------------------------------------------------

def report(request):
    """Report of the user's symptom entries, narrowed by the filters the user
    picks. The filters are sent in the URL (GET), so a report can be bookmarked
    and re-run after the data changes."""
    # request.GET is empty the first time the page is opened, so the form is
    # "unbound" and the report simply shows everything.
    form = ReportFilterForm(request.GET or None)

    matching = SymptomEntry.objects.filter(user=current_user())
    filters_ok = True

    if form.is_bound:
        if form.is_valid():
            data = form.cleaned_data
            # Each filter is only applied if the user filled it in. Django
            # turns these into one SQL query with a WHERE clause (and a join
            # to the link table when filtering by trigger).
            if data["start_date"]:
                matching = matching.filter(entry_date__gte=data["start_date"])
            if data["end_date"]:
                matching = matching.filter(entry_date__lte=data["end_date"])
            if data["location"]:
                matching = matching.filter(location=data["location"])
            if data["trigger"]:
                matching = matching.filter(triggers=data["trigger"])
            if data["min_severity"] is not None:
                matching = matching.filter(severity__gte=data["min_severity"])
            if data["max_severity"] is not None:
                matching = matching.filter(severity__lte=data["max_severity"])
        else:
            filters_ok = False  # show the form errors instead of a report

    context = {"form": form, "filters_ok": filters_ok}

    if filters_ok:
        # Summary statistics over exactly the rows the filters matched.
        context["stats"] = matching.aggregate(
            total=Count("id"),
            avg_severity=Avg("severity"),
            min_severity=Min("severity"),
            max_severity=Max("severity"),
        )
        # For the matched entries: how many times each trigger appears and the
        # average severity when it does. Uses the link table.
        context["trigger_counts"] = (
            SymptomEntryTrigger.objects.filter(entry__in=matching)
            .values("trigger__name")
            .annotate(entries=Count("id"), avg_severity=Avg("entry__severity"))
            .order_by("-entries", "trigger__name")
        )
        context["entries"] = matching.select_related("location").prefetch_related("triggers")

    return render(request, "tracker/report.html", context)
