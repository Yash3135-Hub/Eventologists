from django.urls import path
from . import views

urlpatterns = [
    path("", views.vendor_list, name="vendor_list"),
    path("create/", views.vendor_create, name="vendor_create"),
    path("<int:pk>/", views.vendor_detail, name="vendor_detail"),
]