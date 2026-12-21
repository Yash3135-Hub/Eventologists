from django.urls import path
from . import views

urlpatterns = [
    path("", views.guest_list, name="guest_list"),
    path("create/", views.guest_create, name="guest_create"),
    path("export/csv/", views.export_guests_csv, name="guest_export_csv"),
    path("export/pdf/", views.export_guests_pdf, name="guest_export_pdf"),
    path("<int:pk>/edit/", views.guest_update, name="guest_update"),
    path("<int:pk>/delete/", views.guest_delete, name="guest_delete"),
    path("<int:pk>/rsvp/", views.update_rsvp, name="update_rsvp"),
    path("rsvp/<uuid:token>/", views.public_rsvp, name="public_rsvp"),
]
