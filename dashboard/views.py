from datetime import date
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import render
from bookings.models import VendorBooking
from events.models import Event, EventTask
from guests.models import Guest


@login_required
def overview(request):
    today = date.today()
    user_events = Event.objects.filter(
        Q(client=request.user) | Q(planner=request.user)
    ).order_by("event_date", "title")

    selected_event_id = request.GET.get("event", "").strip()
    selected_event = None
    events = user_events

    if selected_event_id.isdigit():
        selected_event = user_events.filter(pk=int(selected_event_id)).first()
        if selected_event:
            events = user_events.filter(pk=selected_event.pk)
        else:
            selected_event_id = ""

    upcoming_events = events.filter(event_date__gte=today).order_by("event_date")[:5]

    total_events = events.count()
    active_events = events.filter(
        status__in=[Event.Status.PLANNING, Event.Status.CONFIRMED]
    ).count()
    total_budget = (
        events.aggregate(total=Sum("estimated_budget"))["total"] or Decimal("0.00")
    )
    pending_tasks = EventTask.objects.filter(
        event__in=events,
        is_completed=False,
    ).count()

    active_bookings = VendorBooking.objects.filter(
        event__in=events
    ).exclude(status=VendorBooking.Status.CANCELLED)

    booked_spend = sum((b.agreed_amount for b in active_bookings), Decimal("0.00"))
    advance_paid = sum((b.advance_paid for b in active_bookings), Decimal("0.00"))
    balance_due = sum((b.balance_due for b in active_bookings), Decimal("0.00"))
    is_over_budget = booked_spend > total_budget

    budget_chart_labels = [
        "Estimated Budget",
        "Booked Spend",
        "Advance Paid",
        "Balance Due",
    ]
    budget_chart_values = [
        float(total_budget),
        float(booked_spend),
        float(advance_paid),
        float(balance_due),
    ]

    guests = Guest.objects.filter(event__in=events)
    rsvp_chart_labels = [label for _, label in Guest.RsvpStatus.choices]
    rsvp_chart_values = [
        guests.filter(rsvp_status=value).count()
        for value, _ in Guest.RsvpStatus.choices
    ]

    return render(
        request,
        "dashboard/overview.html",
        {
            "events_filter_list": user_events,
            "selected_event_id": selected_event_id,
            "selected_event": selected_event,
            "total_events": total_events,
            "active_events": active_events,
            "total_budget": total_budget,
            "booked_spend": booked_spend,
            "advance_paid": advance_paid,
            "balance_due": balance_due,
            "is_over_budget": is_over_budget,
            "pending_tasks": pending_tasks,
            "upcoming_events": upcoming_events,
            "budget_chart_labels": budget_chart_labels,
            "budget_chart_values": budget_chart_values,
            "rsvp_chart_labels": rsvp_chart_labels,
            "rsvp_chart_values": rsvp_chart_values,
        },
    )
