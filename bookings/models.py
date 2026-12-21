from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils import timezone
from events.models import Event
from vendors.models import Vendor, VendorService


def sync_booking_advance_paid(booking):
    total = booking.payments.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    booking.advance_paid = total
    booking.save(update_fields=["advance_paid"])


class VendorBooking(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        CONFIRMED = "CONFIRMED", "Confirmed"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    vendor = models.ForeignKey(
        Vendor,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    service = models.ForeignKey(
        VendorService,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bookings",
    )
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        help_text="Plates, days, or event units",
    )
    agreed_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    advance_paid = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(0)],
    )
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PENDING,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.vendor.business_name} -> {self.event.title}"

    @property
    def balance_due(self):
        if self.status == self.Status.CANCELLED:
            return Decimal("0.00")
        return max(
            (self.agreed_amount or Decimal("0.00")) - (self.advance_paid or Decimal("0.00")),
            Decimal("0.00"),
        )


class Payment(models.Model):
    class PaymentMode(models.TextChoices):
        UPI = "UPI", "UPI"
        CASH = "CASH", "Cash"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"
        CARD = "CARD", "Card"

    booking = models.ForeignKey(
        VendorBooking,
        on_delete=models.CASCADE,
        related_name="payments",
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    payment_date = models.DateField(default=timezone.localdate)
    mode = models.CharField(
        max_length=20,
        choices=PaymentMode.choices,
        default=PaymentMode.UPI,
    )
    reference_no = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-payment_date", "-id"]

    def __str__(self):
        return f"{self.booking} - ₹{self.amount} ({self.get_mode_display()})"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        sync_booking_advance_paid(self.booking)

    def delete(self, *args, **kwargs):
        booking = self.booking
        super().delete(*args, **kwargs)
        sync_booking_advance_paid(booking)
