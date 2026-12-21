from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Event(models.Model):
    class EventType(models.TextChoices):
        WEDDING = "WEDDING", "Wedding & Reception"
        CORPORATE = "CORPORATE", "Corporate Event / Seminar"
        BIRTHDAY = "BIRTHDAY", "Birthday / Celebration"
        EXHIBITION = "EXHIBITION", "Exhibition / Launch"
        OTHER = "OTHER", "Other Event"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PLANNING = "PLANNING", "Planning"
        CONFIRMED = "CONFIRMED", "Confirmed"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    title = models.CharField(max_length=180)
    event_type = models.CharField(
        max_length=20,
        choices=EventType.choices,
        default=EventType.OTHER,
    )
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="client_events",
    )
    planner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_events",
    )
    event_date = models.DateField()
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    venue_name = models.CharField(max_length=180)
    venue_address = models.TextField(blank=True)
    estimated_guests = models.PositiveIntegerField(
        default=50,
        validators=[MinValueValidator(1)],
    )
    estimated_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["event_date", "-created_at"]

    def __str__(self):
        return f"{self.title} ({self.event_date})"

    @property
    def booked_vendor_cost(self):
        if not hasattr(self, "bookings"):
            return Decimal("0.00")
        total = sum(
            (b.agreed_amount for b in self.bookings.exclude(status="CANCELLED")),
            Decimal("0.00"),
        )
        return total

    @property
    def remaining_budget(self):
        return (self.estimated_budget or Decimal("0.00")) - self.booked_vendor_cost


class EventTask(models.Model):
    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    title = models.CharField(max_length=180)
    due_date = models.DateField(null=True, blank=True)
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["is_completed", "due_date", "id"]

    def __str__(self):
        return f"{self.title} - {self.event.title}"