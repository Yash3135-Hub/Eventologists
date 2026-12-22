import calendar
from datetime import date
from bookings.models import VendorBooking
from events.models import Event


def find_booking_conflicts(
    event_date,
    venue_name="",
    vendor=None,
    exclude_booking_id=None,
    user_events=None,
):
    base_qs = VendorBooking.objects.select_related("event", "vendor").exclude(
        status=VendorBooking.Status.CANCELLED
    )
    if user_events is not None:
        base_qs = base_qs.filter(event__in=user_events)
    if exclude_booking_id:
        base_qs = base_qs.exclude(pk=exclude_booking_id)

    venue_conflicts = VendorBooking.objects.none()
    if event_date and venue_name:
        venue_conflicts = base_qs.filter(
            event__event_date=event_date,
            event__venue_name__iexact=venue_name.strip(),
        )

    vendor_conflicts = VendorBooking.objects.none()
    if event_date and vendor is not None:
        vendor_conflicts = base_qs.filter(
            event__event_date=event_date,
            vendor=vendor,
        )

    return venue_conflicts, vendor_conflicts


def build_event_calendar(events_qs, year, month):
    cal = calendar.Calendar(firstweekday=0)  # Monday start
    month_days = cal.monthdatescalendar(year, month)

    events_by_date = {}
    for ev in events_qs:
        events_by_date.setdefault(ev.event_date, []).append(ev)

    venue_dates = {}
    for ev in events_qs:
        key = (ev.event_date, (ev.venue_name or "").strip().lower())
        if key[1]:
            venue_dates[key] = venue_dates.get(key, 0) + 1

    weeks = []
    for week in month_days:
        week_cells = []
        for day in week:
            day_events = events_by_date.get(day, [])
            has_venue_overlap = any(
                venue_dates.get((day, (e.venue_name or "").strip().lower()), 0) > 1
                for e in day_events
            )
            week_cells.append(
                {
                    "date": day,
                    "in_month": day.month == month,
                    "is_today": day == date.today(),
                    "events": day_events,
                    "has_venue_overlap": has_venue_overlap,
                }
            )
        weeks.append(week_cells)
    return weeks
