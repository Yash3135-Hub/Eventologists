from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from bookings.models import VendorBooking
from guests.models import Guest
from .forms import EventForm, EventTaskForm
from .models import Event, EventTask


def _user_events_queryset(user):
    return Event.objects.filter(Q(client=user) | Q(planner=user))


def _build_rsvp_chart_data(guests_queryset):
    labels = [label for _, label in Guest.RsvpStatus.choices]
    counts = [
        guests_queryset.filter(rsvp_status=value).count()
        for value, _ in Guest.RsvpStatus.choices
    ]
    return labels, counts


@login_required
def dashboard_overview(request):
    events = _user_events_queryset(request.user)
    active_bookings = VendorBooking.objects.filter(
        event__in=events
    ).exclude(status=VendorBooking.Status.CANCELLED)
    guests = Guest.objects.filter(event__in=events)

    total_estimated_budget = (
        events.aggregate(total=Sum("estimated_budget"))["total"] or Decimal("0.00")
    )
    booked_spend = sum((b.agreed_amount for b in active_bookings), Decimal("0.00"))
    advance_paid = sum((b.advance_paid for b in active_bookings), Decimal("0.00"))
    balance_due = sum((b.balance_due for b in active_bookings), Decimal("0.00"))

    budget_chart_labels = [
        "Estimated Budget",
        "Booked Spend",
        "Advance Paid",
        "Balance Due",
    ]
    budget_chart_values = [
        float(total_estimated_budget),
        float(booked_spend),
        float(advance_paid),
        float(balance_due),
    ]
    rsvp_chart_labels, rsvp_chart_values = _build_rsvp_chart_data(guests)

    return render(
        request,
        "dashboard/overview.html",
        {
            "total_events": events.count(),
            "total_estimated_budget": total_estimated_budget,
            "booked_spend": booked_spend,
            "advance_paid": advance_paid,
            "balance_due": balance_due,
            "budget_chart_labels": budget_chart_labels,
            "budget_chart_values": budget_chart_values,
            "rsvp_chart_labels": rsvp_chart_labels,
            "rsvp_chart_values": rsvp_chart_values,
        },
    )


@login_required
def event_list(request):
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()

    events = _user_events_queryset(request.user).prefetch_related("tasks")
    if q:
        events = events.filter(
            Q(title__icontains=q) | Q(venue_name__icontains=q)
        )
    if status:
        events = events.filter(status=status)

    paginator = Paginator(events, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "events/event_list.html",
        {
            "events": page_obj.object_list,
            "page_obj": page_obj,
            "q": q,
            "selected_status": status,
            "status_choices": Event.Status.choices,
        },
    )


@login_required
def event_create(request):
    if request.method == "POST":
        form = EventForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.client = request.user
            event.save()
            messages.success(request, f"Event '{event.title}' created successfully.")
            return redirect("event_detail", pk=event.pk)
    else:
        form = EventForm()
    return render(request, "events/event_form.html", {"form": form})


@login_required
def event_detail(request, pk):
    event = get_object_or_404(
        _user_events_queryset(request.user)
        .select_related("client", "planner")
        .prefetch_related(
            "tasks",
            "bookings__vendor",
            "bookings__service",
            "guests",
        ),
        pk=pk,
    )
    tasks = event.tasks.all()
    task_form = EventTaskForm()

    if request.method == "POST":
        task_form = EventTaskForm(request.POST)
        if task_form.is_valid():
            task = task_form.save(commit=False)
            task.event = event
            task.save()
            messages.success(request, f"Task '{task.title}' added.")
            return redirect("event_detail", pk=event.pk)

    total_tasks = tasks.count()
    completed_tasks = tasks.filter(is_completed=True).count()
    progress_percent = int((completed_tasks / total_tasks) * 100) if total_tasks else 0

    bookings = event.bookings.all()
    active_bookings = bookings.exclude(status=VendorBooking.Status.CANCELLED)
    booked_spend = sum((b.agreed_amount for b in active_bookings), Decimal("0.00"))
    advance_paid = sum((b.advance_paid for b in active_bookings), Decimal("0.00"))
    balance_due = sum((b.balance_due for b in active_bookings), Decimal("0.00"))
    remaining_budget = (event.estimated_budget or Decimal("0.00")) - booked_spend

    guests = event.guests.all()
    confirmed_guests = guests.filter(
        rsvp_status__in=[Guest.RsvpStatus.CONFIRMED, Guest.RsvpStatus.ATTENDED]
    )
    invited_heads = sum(g.total_headcount for g in guests)
    confirmed_heads = sum(g.total_headcount for g in confirmed_guests)

    budget_chart_labels = [
        "Estimated Budget",
        "Booked Spend",
        "Advance Paid",
        "Balance Due",
    ]
    budget_chart_values = [
        float(event.estimated_budget or Decimal("0.00")),
        float(booked_spend),
        float(advance_paid),
        float(balance_due),
    ]
    rsvp_chart_labels, rsvp_chart_values = _build_rsvp_chart_data(guests)

    return render(
        request,
        "events/event_detail.html",
        {
            "event": event,
            "tasks": tasks,
            "task_form": task_form,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "progress_percent": progress_percent,
            "bookings": bookings,
            "booked_spend": booked_spend,
            "advance_paid": advance_paid,
            "balance_due": balance_due,
            "remaining_budget": remaining_budget,
            "guests": guests,
            "invited_heads": invited_heads,
            "confirmed_heads": confirmed_heads,
            "budget_chart_labels": budget_chart_labels,
            "budget_chart_values": budget_chart_values,
            "rsvp_chart_labels": rsvp_chart_labels,
            "rsvp_chart_values": rsvp_chart_values,
        },
    )


@login_required
def event_update(request, pk):
    event = get_object_or_404(_user_events_queryset(request.user), pk=pk)
    if request.method == "POST":
        form = EventForm(request.POST, instance=event)
        if form.is_valid():
            form.save()
            messages.success(request, f"Event '{event.title}' updated.")
            return redirect("event_detail", pk=event.pk)
    else:
        form = EventForm(instance=event)
    return render(
        request,
        "events/event_form.html",
        {"form": form, "is_edit": True, "event": event},
    )


@login_required
def toggle_task(request, pk, task_pk):
    if request.method == "POST":
        event = get_object_or_404(_user_events_queryset(request.user), pk=pk)
        task = get_object_or_404(EventTask, pk=task_pk, event=event)
        task.is_completed = not task.is_completed
        task.save()
        messages.info(request, f"Updated task '{task.title}'.")
    return redirect("event_detail", pk=pk)
