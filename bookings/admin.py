from django.contrib import admin
from .models import VendorBooking


@admin.register(VendorBooking)
class VendorBookingAdmin(admin.ModelAdmin):
    list_display = ("event", "vendor", "service", "quantity", "agreed_amount", "advance_paid", "status")
    list_filter = ("status", "vendor__category")
    search_fields = ("event__title", "vendor__business_name", "service__name")