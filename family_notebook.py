"""Pure-Python helpers for GharSaathi's Family Memory & Call Reminder Notebook.

No Streamlit dependency so every calculation and calendar export is easy to test offline.
"""

from __future__ import annotations

import calendar
import html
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


def build_printable_summary_html(
    res: dict[str, Any],
    language_label: str,
    safety: dict[str, Any] | None = None,
) -> str:
    """Build a standalone, large-print, print-friendly HTML fridge card."""
    doc_type = html.escape(str(res.get("doc_type") or "Document"))
    lang = html.escape(language_label)
    headline = html.escape(str(res.get("headline") or ""))
    points_html = "".join(f"<li>{html.escape(str(p))}</li>" for p in (res.get("simple_points") or []))

    safety_html = ""
    red_flags = [str(f) for f in (res.get("red_flags") or []) if str(f).strip()]
    if (safety and safety.get("scam_prob", 0.0) >= 0.5) or red_flags:
        pct = f" ({round(safety['scam_prob'] * 100)}% risk)" if safety and safety.get("scam_prob", 0.0) >= 0.5 else ""
        rf_items = "".join(f"<li>{html.escape(rf)}</li>" for rf in red_flags)
        rf_list = f"<ul>{rf_items}</ul>" if rf_items else ""
        safety_html = (
            f'<div class="warn"><strong>STOP! Possible Scam{pct}</strong>'
            f"<p>Do NOT click links or share OTP/PIN. Call family first.</p>{rf_list}</div>"
        )

    sched = res.get("medicine_schedule") or {}
    sched_html = ""
    if any(sched.get(slot) for slot in ("morning", "afternoon", "night", "as_needed")):
        cards = []
        for key, label in [
            ("morning", "Morning"),
            ("afternoon", "Afternoon"),
            ("night", "Night"),
            ("as_needed", "Only If Needed"),
        ]:
            items = sched.get(key) or []
            if items:
                li = "".join(f"<li>{html.escape(str(item))}</li>" for item in items)
                cards.append(f'<div class="slot"><h3>{label}</h3><ul>{li}</ul></div>')
        sched_html = f'<section><h2>Daily Medicine Routine</h2><div class="grid">{"".join(cards)}</div></section>'

    dates = [str(d) for d in (res.get("important_dates_or_amounts") or []) if str(d).strip()]
    dates_html = ""
    if dates:
        li = "".join(f"<li><strong>{html.escape(d)}</strong></li>" for d in dates)
        dates_html = f'<div class="dates"><h2>Important Dates, Doses &amp; Amounts</h2><ul>{li}</ul></div>'

    note = str(res.get("safety_note") or "").strip()
    note_html = f'<div class="note">{html.escape(note)}</div>' if note else ""

    hi = str(res.get("hindi_backup") or "").strip()
    hi_html = f'<section><h2>Simple Hindi Backup</h2><p>{html.escape(hi)}</p></section>' if hi else ""

    wa = str(res.get("family_whatsapp_summary") or "").strip()
    wa_html = f'<section><h2>Family Summary</h2><p>{html.escape(wa)}</p></section>' if wa else ""

    printed_on = date.today().isoformat()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GharSaathi Summary - {doc_type}</title>
<style>
  body {{ font-family: 'Nunito', 'Noto Sans Devanagari', Arial, sans-serif; background: #FAF3E6; color: #3B261C; margin: 0; padding: 24px; line-height: 1.65; font-size: 20px; }}
  .card {{ max-width: 760px; margin: 0 auto; background: #FFFDF8; border: 2.5px solid #DFCCB0; border-radius: 22px; padding: 28px 32px; box-shadow: 0 8px 24px rgba(59, 38, 28, 0.10); }}
  header {{ border-bottom: 2px dashed #DFCCB0; padding-bottom: 14px; margin-bottom: 18px; }}
  .brand {{ color: #6B2737; font-family: Georgia, 'Noto Serif Devanagari', serif; font-weight: 800; font-size: 28px; margin: 0; }}
  .meta {{ color: #62463A; font-size: 16px; margin-top: 4px; }}
  h1 {{ font-family: Georgia, 'Noto Serif Devanagari', serif; font-size: 28px; margin: 12px 0; color: #3B261C; }}
  h2 {{ font-family: Georgia, 'Noto Serif Devanagari', serif; font-size: 22px; margin: 20px 0 8px; color: #6B2737; }}
  h3 {{ font-size: 19px; margin: 0 0 6px; color: #3B261C; }}
  ul {{ margin: 6px 0; padding-left: 24px; }}
  .warn {{ background: #FDF2F2; border: 3px solid #B91C1C; border-left: 10px solid #B91C1C; color: #7F1D1D; border-radius: 14px; padding: 14px 18px; margin: 14px 0; }}
  .dates {{ background: #FDF4D7; border: 2px solid #D9B15F; border-left: 7px solid #C27803; border-radius: 14px; padding: 12px 18px; margin: 16px 0; }}
  .note {{ background: #FCEADE; border-left: 5px solid #B85D43; border-radius: 10px; padding: 10px 16px; margin: 14px 0; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }}
  .slot {{ background: #F5EBDA; border: 2px solid #DFCCB0; border-radius: 12px; padding: 10px 14px; }}
  footer {{ margin-top: 22px; font-size: 14px; color: #62463A; text-align: center; border-top: 1.5px dashed #DFCCB0; padding-top: 12px; }}
  @media print {{ body {{ background: #ffffff; padding: 0; }} .card {{ border-width: 2px; box-shadow: none; }} .no-print {{ display: none; }} }}
  .print-btn {{ display: inline-block; margin-top: 12px; padding: 10px 18px; background: #B85D43; color: #FFFDF8; border: none; border-radius: 12px; font-size: 18px; font-weight: 700; cursor: pointer; }}
</style>
</head>
<body>
  <div class="card">
    <header>
      <p class="brand">GharSaathi Summary Card</p>
      <div class="meta">{doc_type} &bull; {lang} &bull; Saved {printed_on}</div>
      <button class="print-btn no-print" onclick="window.print()">Print or Save as PDF</button>
    </header>
    {safety_html}
    <h1>{headline}</h1>
    <ul>{points_html}</ul>
    {sched_html}
    {dates_html}
    {note_html}
    {hi_html}
    {wa_html}
    <footer>Prepared gently by GharSaathi &bull; Always double-check medical instructions with your doctor or family.</footer>
  </div>
</body>
</html>
"""


def people_called_this_week(contacts: list[dict[str, str]], today: date | None = None) -> int:
    """Count people marked as called in the last 7 days."""
    ref = today or date.today()
    count = 0
    for c in contacts:
        try:
            age = (ref - date.fromisoformat(c.get("last_called") or "")).days
        except ValueError:
            continue
        count += 0 <= age < 7
    return count


def next_person_to_call(contacts: list[dict[str, str]]) -> int | None:
    """Index of whoever has waited longest (never called comes first)."""
    if not contacts:
        return None
    return min(range(len(contacts)), key=lambda i: contacts[i].get("last_called") or "")
