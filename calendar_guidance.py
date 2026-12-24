"""Calendar display facts after the caller has checked entry visibility.

No queries, mutations, notification claims or new authority live here.
"""
from datetime import date, datetime, timedelta
import re

_PLAIN = (
    (r"title is required", "Give the item a name."),
    (r"end_date cannot be before start_date", "The end date can't be before the start date."),
    (r"start_date must be a YYYY-MM-DD date", "Pick the date it starts."),
    (r"(end_date|until) must be a YYYY-MM-DD date", "That end date was not understood. Pick it again."),
    (r"start_time must be HH:MM", "Enter the start time as hours and minutes, like 14:30."),
    (r"end_time must be HH:MM", "Enter the end time as hours and minutes, like 16:00."),
    (r"meeting link must start with", "The meeting link must start with http:// or https://"),
)


def plain_error(message):
    """A save refusal in the reader's words: storage names fields the way the database
    does ("end_date cannot be before start_date"); the form should not."""
    text = str(message or "")
    for pattern, plain in _PLAIN:
        if re.search(pattern, text):
            return plain
    return text


def _day(iso, year=True):
    try:
        d = date.fromisoformat(str(iso)[:10])
    except ValueError:
        return str(iso or "")
    return d.strftime("%a, %b ") + str(d.day) + (f", {d.year}" if year else "")


def when_label(e):
    """'Tue, Oct 20, 2026 · 09:30–11:30' / 'Tue, Oct 20 – Fri, Oct 23, 2026 · All day'."""
    return " · ".join(schedule_parts(e))


def schedule_parts(e, *, current_year=None):
    """Keep dates and hours together when wrapping, omitting only an unambiguous current year."""
    start, end = e.get("start_date"), e.get("end_date")
    show_year = str(start)[:4] != str(current_year) or str(end or start)[:4] != str(current_year)
    if end and end != start:
        days = f"{_day(start, year=str(start)[:4] != str(end)[:4])} – {_day(end, year=show_year)}"
    else:
        days = _day(start, year=show_year)
    if e.get("start_time"):
        hours = e["start_time"] + (f"–{e['end_time']}" if e.get("end_time") else "")
    else:
        hours = e.get("time_note") or "All day"
    return days, hours


def entry(e, *, now, restore_days, owner="", linked=False, series=None):
    status = e.get("status")
    states = {
        "confirmed": ("Confirmed on the office calendar", "The schedule is marked confirmed. This is not a room approval or an email delivery receipt.",
                      "Check the date, people and location; edit this item if the plan changes."),
        "tentative": ("Tentative — check before making plans", "The date or arrangements are not final.",
                      "Check with the organiser, then update the status when the plan is settled."),
        "postponed": ("Postponed — a new schedule needs checking", "The displayed dates belong to a postponed item; do not assume it will take place then.",
                      "Check the replacement dates with the organiser, then update the schedule and status."),
        "cancelled": ("Cancelled on the office calendar", "This item is hidden from normal calendar views. Its history is kept.",
                      "Review the cancellation and any linked room or activity before restoring."),
    }
    heading, meaning, step = states.get(status, (
        "Check this item's status", "The saved status is not recognised.", "Review the item with the organiser before making plans."))
    restore = False
    if status == "cancelled":
        # Match cal_restore's existing boundary, including legacy undated cancellations.
        stamp = e.get("cancelled_at")
        try:
            restore = not stamp or now - datetime.fromisoformat(stamp) <= timedelta(days=restore_days)
        except (ValueError, TypeError):
            return {"state": "cancelled", "heading": heading, "meaning": meaning,
                    "step": "The restore timing could not be checked. Ask the system administrator to review the cancellation record.",
                    "actor": "The organiser or system administrator", "scope": "Review linked records separately.", "can_restore": False}
        if not restore:
            step = f"The {restore_days}-day restore period has ended. Check with the organiser before adding a replacement."
    scope = "Changes here apply to the whole series." if e.get("rrule") else "Changes here apply to this item."
    if series and series.get("occ") and status != "cancelled":
        scope += " Use Change just this one or Skip this date below to affect only the selected occurrence."
    if linked:
        scope += " The linked CSS activity controls its title, dates and venue. Cancelling this calendar item does not cancel that activity."
    return {"state": status or "unknown", "heading": heading, "meaning": meaning, "step": step,
            "actor": ("Organiser / owning unit: " + owner) if owner else "The organiser or a staff member who can see this item",
            "scope": scope, "can_restore": restore}
