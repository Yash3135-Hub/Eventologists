import csv
from datetime import datetime
import io

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from events.models import Event
from .forms import GuestForm, PublicRSVPForm
from .models import Guest


def _user_events(user):
    return Event.objects.filter(Q(client=user) | Q(planner=user))


def _parse_date(val):
    try:
        return datetime.strptime(val, "%Y-%m-%d").date() if val else None
    except ValueError:
        return None


def _filtered_guests_qs(request, user_events):
    event_id = request.GET.get("event", "").strip()
    rsvp = request.GET.get("rsvp", "").strip()
    q = request.GET.get("q", "").strip()
    date_from = _parse_date(request.GET.get("date_from", "").strip())
    date_to = _parse_date(request.GET.get("date_to", "").strip())

    guests = Guest.objects.filter(event__in=user_events).select_related("event")
    if event_id.isdigit():
        guests = guests.filter(event_id=int(event_id))
    else:
        event_id = ""
    if rsvp:
        guests = guests.filter(rsvp_status=rsvp)
    if q:
        guests = guests.filter(
            Q(full_name__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
        )
    if date_from:
        guests = guests.filter(event__event_date__gte=date_from)
    if date_to:
        guests = guests.filter(event__event_date__lte=date_to)

    return guests, event_id, rsvp, q, date_from, date_to


@login_required
def guest_list(request):
    user_events = _user_events(request.user)
    guests, event_id, rsvp, q, date_from, date_to = _filtered_guests_qs(
        request, user_events
    )

    confirmed_guests = guests.filter(
        rsvp_status__in=[Guest.RsvpStatus.CONFIRMED, Guest.RsvpStatus.ATTENDED]
    )
    total_invited_heads = sum(g.total_headcount for g in guests)
    total_confirmed_heads = sum(g.total_headcount for g in confirmed_guests)

    paginator = Paginator(guests, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "guests/guest_list.html",
        {
            "guests": page_obj.object_list,
            "page_obj": page_obj,
            "events": user_events,
            "selected_event": event_id,
            "selected_rsvp": rsvp,
            "q": q,
            "date_from": date_from.isoformat() if date_from else "",
            "date_to": date_to.isoformat() if date_to else "",
            "rsvp_choices": Guest.RsvpStatus.choices,
            "total_invited_heads": total_invited_heads,
            "total_confirmed_heads": total_confirmed_heads,
        },
    )


@login_required
def export_guests_csv(request):
    user_events = _user_events(request.user)
    guests, event_id, _, _, _, _ = _filtered_guests_qs(request, user_events)
    guest_rows = list(guests)

    confirmed_statuses = {Guest.RsvpStatus.CONFIRMED, Guest.RsvpStatus.ATTENDED}
    total_heads = sum(g.total_headcount for g in guest_rows)
    confirmed_heads = sum(
        g.total_headcount for g in guest_rows if g.rsvp_status in confirmed_statuses
    )

    filename = f"guests_event_{event_id}.csv" if event_id else "guests_all.csv"
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("\ufeff")

    writer = csv.writer(response)
    writer.writerow([
        "Event",
        "Full Name",
        "Phone",
        "Email",
        "Group",
        "Plus Ones",
        "Total Headcount",
        "RSVP Status",
        "Meal Preference",
    ])

    for g in guest_rows:
        meal_val = (
            g.get_meal_preference_display()
            if hasattr(g, "get_meal_preference_display")
            else (g.meal_preference or "Standard")
        )
        writer.writerow([
            g.event.title if g.event else "",
            g.full_name,
            g.phone or "",
            g.email or "",
            g.get_group_display(),
            g.plus_ones,
            g.total_headcount,
            g.get_rsvp_status_display(),
            meal_val,
        ])

    writer.writerow([
        f"TOTAL (Rows: {len(guest_rows)})",
        "",
        "",
        "",
        "",
        "",
        total_heads,
        f"Confirmed Heads: {confirmed_heads}",
        "",
    ])

    return response


@login_required
def export_guests_pdf(request):
    user_events = _user_events(request.user)
    guests, event_id, rsvp, q, date_from, date_to = _filtered_guests_qs(
        request, user_events
    )
    guest_rows = list(guests)

    confirmed_statuses = {Guest.RsvpStatus.CONFIRMED, Guest.RsvpStatus.ATTENDED}
    total_heads = sum(g.total_headcount for g in guest_rows)
    confirmed_heads = sum(
        g.total_headcount for g in guest_rows if g.rsvp_status in confirmed_statuses
    )

    filter_parts = [
        f"Event: {event_id or 'All'}",
        f"RSVP: {rsvp or 'All'}",
        f"Range: {date_from.isoformat() if date_from else 'All'} to {date_to.isoformat() if date_to else 'All'}",
    ]
    if q:
        filter_parts.append(f"Search: {q}")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("Eventologists - Guest List", styles["Title"]),
        Paragraph(" | ".join(filter_parts), styles["Normal"]),
        Spacer(1, 12),
    ]

    data = [["Event", "Guest Name", "Group", "Heads", "RSVP", "Meal"]]
    for g in guest_rows:
        meal_val = (
            g.get_meal_preference_display()
            if hasattr(g, "get_meal_preference_display")
            else (g.meal_preference or "Standard")
        )
        data.append([
            g.event.title[:24] if g.event else "",
            g.full_name[:26],
            g.get_group_display()[:14],
            str(g.total_headcount),
            g.get_rsvp_status_display(),
            str(meal_val)[:18],
        ])

    if len(data) == 1:
        data.append(["-", "No guests found", "-", "0", "-", "-"])

    data.append([
        "TOTAL",
        f"{len(guest_rows)} records",
        "",
        str(total_heads),
        f"Conf: {confirmed_heads}",
        "",
    ])

    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e5e7eb")),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-2, -1), [colors.white, colors.HexColor("#f9fafb")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 10))
    elements.append(
        Paragraph(
            f"<b>Summary:</b> Total Records: {len(guest_rows)} | Total Headcount: {total_heads} | Confirmed Heads: {confirmed_heads}",
            styles["Normal"],
        )
    )
    doc.build(elements)

    filename = f"guests_event_{event_id}.pdf" if event_id else "guests_all.pdf"
    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@login_required
def guest_create(request):
    user_events = _user_events(request.user)
    initial_data = {}
    event_id = request.GET.get("event")
    if event_id and user_events.filter(pk=event_id).exists():
        initial_data["event"] = int(event_id)

    if request.method == "POST":
        form = GuestForm(request.POST)
        form.fields["event"].queryset = user_events
        if form.is_valid():
            guest = form.save()
            messages.success(
                request, f"Guest '{guest.full_name}' added to {guest.event.title}."
            )
            return redirect("guest_list")
    else:
        form = GuestForm(initial=initial_data)
        form.fields["event"].queryset = user_events

    return render(request, "guests/guest_form.html", {"form": form})


@login_required
def guest_update(request, pk):
    user_events = _user_events(request.user)
    guest = get_object_or_404(Guest, pk=pk, event__in=user_events)
    if request.method == "POST":
        form = GuestForm(request.POST, instance=guest)
        form.fields["event"].queryset = user_events
        if form.is_valid():
            form.save()
            messages.success(request, f"Updated guest '{guest.full_name}'.")
            return redirect("guest_list")
    else:
        form = GuestForm(instance=guest)
        form.fields["event"].queryset = user_events
    return render(
        request,
        "guests/guest_form.html",
        {"form": form, "is_edit": True, "guest": guest},
    )


@login_required
def guest_delete(request, pk):
    guest = get_object_or_404(Guest, pk=pk, event__in=_user_events(request.user))
    if request.method == "POST":
        name = guest.full_name
        guest.delete()
        messages.warning(request, f"Removed guest '{name}'.")
        return redirect("guest_list")
    return render(
        request,
        "guests/guest_confirm_delete.html",
        {"guest": guest},
    )


@login_required
def update_rsvp(request, pk):
    if request.method == "POST":
        guest = get_object_or_404(Guest, pk=pk, event__in=_user_events(request.user))
        new_status = request.POST.get("rsvp_status")
        valid_statuses = dict(Guest.RsvpStatus.choices)
        if new_status in valid_statuses:
            guest.rsvp_status = new_status
            guest.save()
            messages.info(
                request,
                f"RSVP updated for {guest.full_name} ({valid_statuses[new_status]}).",
            )
    return redirect("guest_list")


def public_rsvp(request, token):
    guest = get_object_or_404(
        Guest.objects.select_related("event"),
        rsvp_token=token,
    )

    if request.method == "POST":
        form = PublicRSVPForm(request.POST, instance=guest)
        if form.is_valid():
            form.save()
            messages.success(request, "Your RSVP response has been saved.")
            return redirect("public_rsvp", token=guest.rsvp_token)
    else:
        form = PublicRSVPForm(instance=guest)

    return render(
        request,
        "guests/public_rsvp.html",
        {
            "guest": guest,
            "event": guest.event,
            "form": form,
        },
    )
