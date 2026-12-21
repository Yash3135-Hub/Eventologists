from django.contrib import admin
from .models import Guest


@admin.register(Guest)
class GuestAdmin(admin.ModelAdmin):
    list_display = ("full_name", "event", "group", "plus_ones", "rsvp_status", "meal_preference", "phone")
    list_filter = ("rsvp_status", "group", "event")
    search_fields = ("full_name", "phone", "email", "event__title")