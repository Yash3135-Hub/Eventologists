from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Vendor(models.Model):
    class Category(models.TextChoices):
        CATERING = "CATERING", "Catering & Food"
        DECOR = "DECOR", "Stage & Event Decor"
        PHOTOGRAPHY = "PHOTOGRAPHY", "Photography & Videography"
        SOUND_AV = "SOUND_AV", "Sound, DJ & Lighting"
        VENUE = "VENUE", "Banquet / Venue Partner"
        OTHER = "OTHER", "Other Services"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="vendor_profiles",
    )
    business_name = models.CharField(max_length=180)
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.OTHER,
    )
    contact_person = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    city = models.CharField(max_length=80, default="Ahmedabad")
    rating = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        default=4.5,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)],
    )
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["business_name"]

    def __str__(self):
        return f"{self.business_name} ({self.get_category_display()})"


class VendorService(models.Model):
    class PricingUnit(models.TextChoices):
        PER_PLATE = "PER_PLATE", "Per Plate"
        PER_DAY = "PER_DAY", "Per Day"
        PER_EVENT = "PER_EVENT", "Per Event Package"
        PER_HOUR = "PER_HOUR", "Per Hour"

    vendor = models.ForeignKey(
        Vendor,
        on_delete=models.CASCADE,
        related_name="services",
    )
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    base_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    pricing_unit = models.CharField(
        max_length=15,
        choices=PricingUnit.choices,
        default=PricingUnit.PER_EVENT,
    )
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["vendor__business_name", "name"]

    def __str__(self):
        return f"{self.name} — ₹{self.base_price} ({self.get_pricing_unit_display()})"