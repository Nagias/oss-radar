from django.urls import path

from features.interests import views

app_name = "interests"

urlpatterns = [
    path("", views.interests_page, name="page"),
    path("raise/", views.raise_budget, name="raise"),
    path("custom/", views.custom_group, name="custom"),
    path("export/", views.export_profile, name="export"),
    path("import/", views.import_profile, name="import"),
    path("custom/<slug:code>/delete/", views.custom_group_delete, name="custom_delete"),
]
