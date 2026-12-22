import csv
from datetime import datetime
from decimal import Decimal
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
from events.services import find_booking_conflicts
from .forms import PaymentForm, VendorBookingForm
from .models import Payment, VendorBooking


def _user_events(user):
    return Event.objects.filter(Q(client=user) | Q(planner=user))


def _parse_date(val):
    try:
        return datetime.strptime(val, "%Y-%m-%d").date() if val else None
    except ValueError:
        return None


def _filtered_bookings_qs(request, user_events):
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    payment_status = request.GET.get("payment_status", "").strip()
    date_from = _parse_date(request.GET.get("date_from", "").strip())
    date_to = _parse_date(request.GET.get("date_to", "").strip())

    qs = (
        VendorBooking.objects.filter(event__in=user_events)
        .select_related("event", "vendor", "service")
        .prefetch_related("payments")
    )
    if q:
        qs = qs.filter(
            Q(vendor__business_name__icontains=q) | Q(event__title__icontains=q)
        )
    if status:
        qs = qs.filter(status=status)
    if date_from:
        qs = qs.filter(event__event_date__gte=date_from)
    if date_to:
        qs = qs.filter(event__event_date__lte=date_to)

    bookings = list(qs)
    if payment_status == "paid":
        bookings = [
            b
            for b in bookings
            if b.status != VendorBooking.Status.CANCELLED
            and b.balance_due == Decimal("0.00")
        ]
    elif payment_status == "partial":
        bookings = [
            b
            for b in bookings
            if b.status != VendorBooking.Status.CANCELLED
            and b.advance_paid > Decimal("0.00")
            and b.balance_due > Decimal("0.00")
        ]
    elif payment_status == "unpaid":
        bookings = [
            b
            for b in bookings
            if b.status != VendorBooking.Status.CANCELLED
            and b.advance_paid == Decimal("0.00")
        ]

    return bookings, q, status, payment_status, date_from, date_to


@login_required
def booking_list(request):
    user_events = _user_events(request.user)
    filtered_bookings, q, status, payment_status, date_from, date_to = (
        _filtered_bookings_qs(request, user_events)
    )
    active_bookings = [
        b for b in filtered_bookings if b.status != VendorBooking.Status.CANCELLED
    ]

    total_booked = sum((b.agreed_amount for b in active_bookings), Decimal("0.00"))
    total_advance = sum((b.advance_paid for b in active_bookings), Decimal("0.00"))
    total_balance = sum((b.balance_due for b in active_bookings), Decimal("0.00"))

    paginator = Paginator(filtered_bookings, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "bookings/booking_list.html",
        {
            "bookings": page_obj.object_list,
            "page_obj": page_obj,
            "q": q,
            "selected_status": status,
            "selected_payment_status": payment_status,
            "date_from": date_from.isoformat() if date_from else "",
            "date_to": date_to.isoformat() if date_to else "",
            "status_choices": VendorBooking.Status.choices,
            "total_booked": total_booked,
            "total_advance": total_advance,
            "total_balance": total_balance,
        },
    )


@login_required
def export_bookings_csv(request):
    user_events = _user_events(request.user)
    bookings, _, _, _, _, _ = _filtered_bookings_qs(request, user_events)
    active_bookings = [
        b for b in bookings if b.status != VendorBooking.Status.CANCELLED
    ]

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="bookings_report.csv"'
    response.write("\ufeff")

    writer = csv.writer(response)
    writer.writerow(
        ["Event", "Date", "Vendor", "Status", "Agreed", "Advance", "Balance"]
    )
    for b in bookings:
        writer.writerow([
            b.event.title,
            b.event.event_date.isoformat(),
            b.vendor.business_name,
            b.get_status_display(),
            f"{b.agreed_amount:.2f}",
            f"{b.advance_paid:.2f}",
            f"{b.balance_due:.2f}",
        ])
    writer.writerow([
        "TOTAL (Active)",
        "",
        "",
        "",
        f"{sum((b.agreed_amount for b in active_bookings), Decimal('0.00')):.2f}",
        f"{sum((b.advance_paid for b in active_bookings), Decimal('0.00')):.2f}",
        f"{sum((b.balance_due for b in active_bookings), Decimal('0.00')):.2f}",
    ])
    return response


@login_required
def export_bookings_pdf(request):
    user_events = _user_events(request.user)
    bookings, _, status, payment_status, date_from, date_to = _filtered_bookings_qs(
        request, user_events
    )
    active_bookings = [
        b for b in bookings if b.status != VendorBooking.Status.CANCELLED
    ]

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    filters_text = (
        f"Range: {date_from or 'All'} to {date_to or 'All'} | "
        f"Status: {status or 'All'} | Payment: {payment_status or 'All'}"
    )
    elements = [
        Paragraph("Eventologists - Bookings Report", styles["Title"]),
        Paragraph(filters_text, styles["Normal"]),
        Spacer(1, 12),
    ]

    data = [["Event", "Date", "Vendor", "Agreed", "Advance", "Balance"]]
    for b in bookings:
        data.append([
            b.event.title[:22],
            b.event.event_date.isoformat(),
            b.vendor.business_name[:20],
            f"{b.agreed_amount:.2f}",
            f"{b.advance_paid:.2f}",
            f"{b.balance_due:.2f}",
        ])
    data.append([
        "TOTAL",
        "",
        "",
        f"{sum((b.agreed_amount for b in active_bookings), Decimal('0.00')):.2f}",
        f"{sum((b.advance_paid for b in active_bookings), Decimal('0.00')):.2f}",
        f"{sum((b.balance_due for b in active_bookings), Decimal('0.00')):.2f}",
    ])

    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e5e7eb")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)

    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="bookings_report.pdf"'
    return response


@login_required
def booking_create(request):
    user_events = _user_events(request.user)
    initial_data = {}
    event_id = request.GET.get("event")
    if event_id and user_events.filter(pk=event_id).exists():
        initial_data["event"] = int(event_id)

    if request.method == "POST":
        form = VendorBookingForm(request.POST)
        form.fields["event"].queryset = user_events
        if form.is_valid():
            booking = form.save(commit=False)
            venue_conflicts, vendor_conflicts = find_booking_conflicts(
                event_date=booking.event.event_date,
                venue_name=booking.event.venue_name,
                vendor=booking.vendor,
                user_events=user_events,
            )
            if (venue_conflicts.exists() or vendor_conflicts.exists()) and not form.cleaned_data.get(
                "allow_conflict_override"
            ):
                messages.warning(
                    request,
                    "Conflict detected: same date par venue ya vendor already booked hai. Confirm karne ke liye override tick karein.",
                )
                return render(
                    request,
                    "bookings/booking_form.html",
                    {
                        "form": form,
                        "venue_conflicts": venue_conflicts,
                        "vendor_conflicts": vendor_conflicts,
                        "is_edit": False,
                    },
                )

            booking.save()
            messages.success(
                request,
                f"Booked '{booking.vendor.business_name}' for '{booking.event.title}'.",
            )
            return redirect("booking_list")
    else:
        form = VendorBookingForm(initial=initial_data)
        form.fields["event"].queryset = user_events

    return render(request, "bookings/booking_form.html", {"form": form})


@login_required
def booking_update(request, pk):
    user_events = _user_events(request.user)
    booking = get_object_or_404(VendorBooking, pk=pk, event__in=user_events)
    if request.method == "POST":
        form = VendorBookingForm(request.POST, instance=booking)
        form.fields["event"].queryset = user_events
        if form.is_valid():
            updated_booking = form.save(commit=False)
            venue_conflicts, vendor_conflicts = find_booking_conflicts(
                event_date=updated_booking.event.event_date,
                venue_name=updated_booking.event.venue_name,
                vendor=updated_booking.vendor,
                exclude_booking_id=booking.pk,
                user_events=user_events,
            )
            if (venue_conflicts.exists() or vendor_conflicts.exists()) and not form.cleaned_data.get(
                "allow_conflict_override"
            ):
                messages.warning(
                    request,
                    "Conflict detected: same date par venue ya vendor already booked hai. Confirm karne ke liye override tick karein.",
                )
                return render(
                    request,
                    "bookings/booking_form.html",
                    {
                        "form": form,
                        "venue_conflicts": venue_conflicts,
                        "vendor_conflicts": vendor_conflicts,
                        "is_edit": True,
                        "booking": booking,
                    },
                )

            updated_booking.save()
            messages.success(
                request, f"Updated booking for '{updated_booking.event.title}'."
            )
            return redirect("booking_list")
    else:
        form = VendorBookingForm(instance=booking)
        form.fields["event"].queryset = user_events
    return render(
        request,
        "bookings/booking_form.html",
        {"form": form, "is_edit": True, "booking": booking},
    )


@login_required
def booking_delete(request, pk):
    booking = get_object_or_404(
        VendorBooking, pk=pk, event__in=_user_events(request.user)
    )
    if request.method == "POST":
        title = f"{booking.vendor.business_name} ({booking.event.title})"
        booking.delete()
        messages.warning(request, f"Deleted booking: {title}.")
        return redirect("booking_list")
    return render(
        request,
        "bookings/booking_confirm_delete.html",
        {"booking": booking},
    )


@login_required
def payment_create(request, booking_pk):
    booking = get_object_or_404(
        VendorBooking, pk=booking_pk, event__in=_user_events(request.user)
    )

    if request.method == "POST":
        form = PaymentForm(request.POST, booking=booking)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.booking = booking
            payment.save()
            messages.success(
                request,
                f"Installment of ₹{payment.amount} recorded for {booking.vendor.business_name}.",
            )
            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url:
                return redirect(next_url)
            return redirect("event_detail", pk=booking.event.pk)
    else:
        form = PaymentForm(booking=booking)

    return render(
        request,
        "bookings/payment_form.html",
        {
            "form": form,
            "booking": booking,
            "payments": booking.payments.all(),
        },
    )


@login_required
def payment_receipt(request, payment_pk):
    payment = get_object_or_404(
        Payment.objects.select_related(
            "booking__event",
            "booking__vendor",
            "booking__service",
        ),
        pk=payment_pk,
        booking__event__in=_user_events(request.user),
    )
    return render(
        request,
        "bookings/payment_receipt.html",
        {
            "payment": payment,
            "booking": payment.booking,
        },
    )


@login_required
def booking_receipt_pdf(request, pk):
    booking = get_object_or_404(
        VendorBooking.objects.select_related("event", "vendor", "service"),
        pk=pk,
        event__in=_user_events(request.user),
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()

    elements = [
        Paragraph("Eventologists - Booking Receipt", styles["Title"]),
        Spacer(1, 14),
        Paragraph(f"<b>Receipt #:</b> BK-{booking.pk}", styles["Normal"]),
        Paragraph(f"<b>Event:</b> {booking.event.title}", styles["Normal"]),
        Paragraph(f"<b>Vendor:</b> {booking.vendor.business_name}", styles["Normal"]),
        Paragraph(
            f"<b>Package:</b> {booking.service.name if booking.service else 'Custom / General'}",
            styles["Normal"],
        ),
        Paragraph(f"<b>Status:</b> {booking.get_status_display()}", styles["Normal"]),
        Spacer(1, 14),
    ]

    rows = [
        ["Description", "Amount (INR)"],
        ["Agreed Amount", f"{booking.agreed_amount:.2f}"],
        ["Advance Paid", f"{booking.advance_paid:.2f}"],
        ["Balance Due", f"{booking.balance_due:.2f}"],
    ]
    table = Table(rows, colWidths=[260, 140])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)

    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="booking_{booking.pk}_receipt.pdf"'
    return response
