from datetime import date
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import render
from bookings.models import Payment, VendorBooking
from events.models import Event, EventTask
from events.services import build_event_calendar
from guests.models import Guest


def _shift_month(year, month, delta_months):
    idx = (year * 12 + (month - 1)) + delta_months
    return divmod(idx, 12)[0], divmod(idx, 12)[1] + 1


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

    tasks_qs = EventTask.objects.filter(event__in=events, is_completed=False)
    pending_tasks = tasks_qs.count()
    overdue_tasks = tasks_qs.filter(due_date__lt=today).select_related("event")[:5]

    active_bookings = (
        VendorBooking.objects.filter(event__in=events)
        .exclude(status=VendorBooking.Status.CANCELLED)
        .select_related("event", "vendor")
    )

    booked_spend = sum((b.agreed_amount for b in active_bookings), Decimal("0.00"))
    advance_paid = sum((b.advance_paid for b in active_bookings), Decimal("0.00"))
    balance_due = sum((b.balance_due for b in active_bookings), Decimal("0.00"))
    is_over_budget = booked_spend > total_budget

    # Revenue vs Expenses (last 6 months)
    month_labels = []
    revenue_series = []
    expense_series = []
    payments_qs = Payment.objects.filter(booking__event__in=events).exclude(
        booking__status=VendorBooking.Status.CANCELLED
    )

    for offset in range(-5, 1):
        yr, mo = _shift_month(today.year, today.month, offset)
        month_labels.append(date(yr, mo, 1).strftime("%b %Y"))

        rev = (
            payments_qs.filter(payment_date__year=yr, payment_date__month=mo)
            .aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        exp = (
            active_bookings.filter(event__event_date__year=yr, event__event_date__month=mo)
            .aggregate(total=Sum("agreed_amount"))["total"]
            or Decimal("0.00")
        )
        revenue_series.append(float(rev))
        expense_series.append(float(exp))

    # Event Status Breakdown
    status_labels = [label for _, label in Event.Status.choices]
    status_values = [
        events.filter(status=value).count() for value, _ in Event.Status.choices
    ]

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

    guests = Guest.objects.filter(event__in=events).select_related("event")
    rsvp_chart_labels = [label for _, label in Guest.RsvpStatus.choices]
    rsvp_chart_values = [
        guests.filter(rsvp_status=value).count()
        for value, _ in Guest.RsvpStatus.choices
    ]

    # Action Queue
    pending_payment_bookings = [
        b for b in active_bookings if b.balance_due > Decimal("0.00")
    ][:5]
    rsvp_values_map = {
        (key or "").upper(): val for val, key in Guest.RsvpStatus.choices
    }
    pending_rsvp_value = (
        rsvp_values_map.get("PENDING")
        or rsvp_values_map.get("INVITED")
        or rsvp_values_map.get("NO RESPONSE")
    )
    if pending_rsvp_value:
        unconfirmed_rsvps = guests.filter(rsvp_status=pending_rsvp_value)[:5]
    else:
        unconfirmed_rsvps = guests.exclude(
            rsvp_status__in=[Guest.RsvpStatus.CONFIRMED, Guest.RsvpStatus.ATTENDED]
        )[:5]

    # Mini calendar for current month
    cal_year = int(request.GET.get("year") or today.year)
    cal_month = int(request.GET.get("month") or today.month)
    calendar_weeks = build_event_calendar(events, cal_year, cal_month)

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
            "overdue_tasks": overdue_tasks,
            "pending_payment_bookings": pending_payment_bookings,
            "unconfirmed_rsvps": unconfirmed_rsvps,
            "upcoming_events": upcoming_events,
            "month_labels": month_labels,
            "revenue_series": revenue_series,
            "expense_series": expense_series,
            "status_labels": status_labels,
            "status_values": status_values,
            "budget_chart_labels": budget_chart_labels,
            "budget_chart_values": budget_chart_values,
            "rsvp_chart_labels": rsvp_chart_labels,
            "rsvp_chart_values": rsvp_chart_values,
            "calendar_weeks": calendar_weeks,
            "cal_year": cal_year,
            "cal_month": cal_month,
        },
    )
