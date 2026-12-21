from django.contrib import admin
from .models import Vendor, VendorService


class VendorServiceInline(admin.TabularInline):
    model = VendorService
    extra = 1


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ("business_name", "category", "city", "contact_person", "phone", "rating", "is_active")
    list_filter = ("category", "city", "is_active")
    search_fields = ("business_name", "contact_person", "phone", "city")
    inlines = [VendorServiceInline]


@admin.register(VendorService)
class VendorServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "vendor", "base_price", "pricing_unit", "is_available")
    list_filter = ("pricing_unit", "is_available")
    search_fields = ("name", "vendor__business_name")