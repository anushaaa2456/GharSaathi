"""Pure-Python helpers for GharSaathi's Family Memory & Call Reminder Notebook.

No Streamlit dependency so every calculation and calendar export is easy to test offline.
"""

from __future__ import annotations

import calendar
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

CALL_CADENCES: dict[str, int | None] = {
    "No reminder": None,
    "Every week": 7,
    "Every 2 weeks": 14,
    "Every month": 30,
}

EVENT_TYPES = ["🎂 Birthday", "💍 Anniversary", "🌼 Special Day"]

MONTH_NAMES = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def _safe_date(year: int, month: int, day: int) -> date:
    """Clamp day to valid calendar range (handles Feb 29 on non-leap years as Feb 28)."""
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(day, last_day))


def days_until_annual_event(month: int, day: int, today: date | None = None) -> int:
    """Return days until the next occurrence of a month/day event (0 if today)."""
    ref = today or date.today()
    candidate = _safe_date(ref.year, month, day)
    if candidate < ref:
        candidate = _safe_date(ref.year + 1, month, day)
    return (candidate - ref).days


def call_reminder_status(
    cadence: str,
    last_called_iso: str | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    """Compute whether a recurring call reminder is upcoming, due today, or overdue."""
    interval = CALL_CADENCES.get(cadence)
    if interval is None:
        return {"enabled": False, "overdue": False, "due_today": False, "days_until_due": None, "label": "No call reminder"}

    ref = today or date.today()
    if not last_called_iso:
        return {
            "enabled": True,
            "overdue": True,
            "due_today": False,
            "days_until_due": 0,
            "label": f"Call reminder ({cadence}): due now (not logged yet)",
        }

    try:
        last_dt = date.fromisoformat(str(last_called_iso).strip()[:10])
    except ValueError:
        return {
            "enabled": True,
            "overdue": True,
            "due_today": False,
            "days_until_due": 0,
            "label": f"Call reminder ({cadence}): due now",
        }

    next_due = last_dt + timedelta(days=interval)
    delta = (next_due - ref).days
    if delta < 0:
        overdue_by = abs(delta)
        unit = "day" if overdue_by == 1 else "days"
        return {
            "enabled": True,
            "overdue": True,
            "due_today": False,
            "days_until_due": delta,
            "label": f"Overdue by {overdue_by} {unit}! Give them a ring.",
        }
    if delta == 0:
        return {
            "enabled": True,
            "overdue": False,
            "due_today": True,
            "days_until_due": 0,
            "label": "Call reminder is due today!",
        }
    unit = "day" if delta == 1 else "days"
    return {
        "enabled": True,
        "overdue": False,
        "due_today": False,
        "days_until_due": delta,
        "label": f"Next call due in {delta} {unit}",
    }


def upcoming_highlights(
    contacts: list[dict[str, Any]],
    events: list[dict[str, Any]],
    today: date | None = None,
    within_days: int = 14,
) -> list[dict[str, Any]]:
    """Collect urgent/upcoming birthdays, anniversaries, and due calls for the home banner."""
    ref = today or date.today()
    items: list[dict[str, Any]] = []

    for event in events:
        try:
            month = int(event.get("month", 0))
            day = int(event.get("day", 0))
            if not (1 <= month <= 12 and 1 <= day <= 31):
                continue
        except (TypeError, ValueError):
            continue
        days_left = days_until_annual_event(month, day, ref)
        if days_left <= within_days:
            when = "Today!" if days_left == 0 else ("Tomorrow!" if days_left == 1 else f"In {days_left} days")
            note = str(event.get("note") or "").strip()
            items.append(
                {
                    "sort_key": days_left,
                    "kind": "event",
                    "text": f"{event.get('event_type', '🎉 Special Day')}: {event.get('person', 'Family')} ({when})",
                    "note": note,
                    "phone": str(event.get("phone") or ""),
                }
            )

    for contact in contacts:
        status = call_reminder_status(
            str(contact.get("cadence") or "No reminder"),
            contact.get("last_called"),
            ref,
        )
        if status["enabled"] and (status["overdue"] or status["due_today"]):
            note = str(contact.get("memory_note") or "").strip()
            items.append(
                {
                    "sort_key": -1 if status["overdue"] else 0,
                    "kind": "call",
                    "text": f"📞 Time to call {contact.get('name', 'Family')}: {status['label']}",
                    "note": note,
                    "phone": str(contact.get("phone") or ""),
                }
            )

    items.sort(key=lambda x: x["sort_key"])
    return items


def _ics_escape(value: str) -> str:
    """Escape text for RFC 5545 iCalendar fields."""
    return (
        str(value)
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def build_ics_calendar(
    contacts: list[dict[str, Any]],
    events: list[dict[str, Any]],
    today: date | None = None,
) -> str:
    """Generate an RFC 5545 .ics calendar file for phone/Google Calendar reminders."""
    ref = today or date.today()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//GharSaathi//Family Reminders//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]

    for event in events:
        try:
            month = int(event.get("month", 0))
            day = int(event.get("day", 0))
            if not (1 <= month <= 12 and 1 <= day <= 31):
                continue
        except (TypeError, ValueError):
            continue
        start_dt = _safe_date(ref.year, month, day)
        if start_dt < ref:
            start_dt = _safe_date(ref.year + 1, month, day)
        end_dt = start_dt + timedelta(days=1)
        summary = f"{event.get('event_type', 'Special Day')} - {event.get('person', 'Family')}"
        desc_parts = ["GharSaathi reminder to call and send warm wishes!"]
        if event.get("note"):
            desc_parts.append(f"Memory note: {event['note']}")
        if event.get("phone"):
            desc_parts.append(f"Phone: {event['phone']}")
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{uuid.uuid4().hex}@gharsaathi",
                f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{start_dt.strftime('%Y%m%d')}",
                f"DTEND;VALUE=DATE:{end_dt.strftime('%Y%m%d')}",
                "RRULE:FREQ=YEARLY",
                f"SUMMARY:{_ics_escape(summary)}",
                f"DESCRIPTION:{_ics_escape(' '.join(desc_parts))}",
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                f"DESCRIPTION:{_ics_escape(summary)}",
                "TRIGGER:-PT15H",
                "END:VALARM",
                "END:VEVENT",
            ]
        )

    rrule_map = {
        "Every week": "FREQ=WEEKLY;INTERVAL=1",
        "Every 2 weeks": "FREQ=WEEKLY;INTERVAL=2",
        "Every month": "FREQ=MONTHLY;INTERVAL=1",
    }
    for contact in contacts:
        cadence = str(contact.get("cadence") or "No reminder")
        rrule = rrule_map.get(cadence)
        if not rrule:
            continue
        interval = CALL_CADENCES[cadence] or 7
        base = ref
        if contact.get("last_called"):
            try:
                candidate = date.fromisoformat(str(contact["last_called"]).strip()[:10]) + timedelta(days=interval)
                if candidate > ref:
                    base = candidate
            except ValueError:
                pass
        end_dt = base + timedelta(days=1)
        name = str(contact.get("name") or "Family")
        summary = f"Call {name} ({cadence})"
        desc_parts = ["Gentle GharSaathi reminder to stay close to family."]
        if contact.get("memory_note"):
            desc_parts.append(f"Remember: {contact['memory_note']}")
        if contact.get("phone"):
            desc_parts.append(f"Phone: {contact['phone']}")
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{uuid.uuid4().hex}@gharsaathi",
                f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{base.strftime('%Y%m%d')}",
                f"DTEND;VALUE=DATE:{end_dt.strftime('%Y%m%d')}",
                f"RRULE:{rrule}",
                f"SUMMARY:{_ics_escape(summary)}",
                f"DESCRIPTION:{_ics_escape(' '.join(desc_parts))}",
                "END:VEVENT",
            ]
        )

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
