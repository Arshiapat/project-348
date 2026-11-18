from django.urls import path

from . import views

app_name = "tracker"

urlpatterns = [
    path("", views.entry_list, name="entry_list"),
    path("entries/new/", views.entry_create, name="entry_create"),
    path("entries/<int:pk>/edit/", views.entry_edit, name="entry_edit"),
    path("entries/<int:pk>/delete/", views.entry_delete, name="entry_delete"),
    path("report/", views.report, name="report"),
]
