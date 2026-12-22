from django.urls import path
from . import views

urlpatterns = [
    path("", views.booking_list, name="booking_list"),
    path("create/", views.booking_create, name="booking_create"),
    path("<int:pk>/edit/", views.booking_update, name="booking_update"),
    path("<int:pk>/delete/", views.booking_delete, name="booking_delete"),
    path("<int:pk>/receipt/pdf/", views.booking_receipt_pdf, name="booking_receipt_pdf"),
    path("<int:booking_pk>/payments/add/", views.payment_create, name="payment_create"),
    path("payments/<int:payment_pk>/receipt/", views.payment_receipt, name="payment_receipt"),
    path("bookings/export/csv/", views.export_bookings_csv, name="export_bookings_csv"),
    path("bookings/export/pdf/", views.export_bookings_pdf, name="export_bookings_pdf"),
]
