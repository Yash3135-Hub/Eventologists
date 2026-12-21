import uuid
from django.core.validators import MinValueValidator
from django.db import models
from events.models import Event


class Guest(models.Model):
    class RsvpStatus(models.TextChoices):
        INVITED = "INVITED", "Invited"
        CONFIRMED = "CONFIRMED", "Confirmed"
        DECLINED = "DECLINED", "Declined"
        ATTENDED = "ATTENDED", "Attended"

    class GuestGroup(models.TextChoices):
        FAMILY = "FAMILY", "Family"
        FRIENDS = "FRIENDS", "Friends"
        CORPORATE = "CORPORATE", "Corporate / Colleagues"
        VIP = "VIP", "VIP / Speaker"
        OTHER = "OTHER", "Other"

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="guests",
    )
    full_name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    group = models.CharField(
        max_length=15,
        choices=GuestGroup.choices,
        default=GuestGroup.OTHER,
    )
    plus_ones = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Extra accompanying guests",
    )
    rsvp_status = models.CharField(
        max_length=15,
        choices=RsvpStatus.choices,
        default=RsvpStatus.INVITED,
    )
    meal_preference = models.CharField(
        max_length=60,
        blank=True,
        help_text="e.g., Regular Veg, Jain, Non-Veg",
    )
    rsvp_token = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["event__event_date", "full_name"]

    def __str__(self):
        return f"{self.full_name} ({self.event.title})"

    @property
    def total_headcount(self):
        return 1 + (self.plus_ones or 0)
