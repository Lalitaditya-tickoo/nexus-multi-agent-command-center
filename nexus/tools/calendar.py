"""
Calendar and reminders tool for NEXUS.
Local JSON-based — no external calendar API required.
Stores events in ~/.nexus/calendar.json
"""
import json
import os
from pathlib import Path
from datetime import datetime, timedelta


CALENDAR_FILE = Path.home() / ".nexus" / "calendar.json"


def _load_calendar() -> list:
    """Load all events."""
    CALENDAR_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not CALENDAR_FILE.exists():
        return []
    try:
        return json.loads(CALENDAR_FILE.read_text())
    except Exception:
        return []


def _save_calendar(events: list):
    """Save events to disk."""
    CALENDAR_FILE.parent.mkdir(parents=True, exist_ok=True)
    CALENDAR_FILE.write_text(json.dumps(events, indent=2, default=str))


def _parse_when(when: str) -> datetime:
    """Parse friendly date strings like 'tomorrow 3pm', 'in 2 hours', etc."""
    when = when.lower().strip()
    now = datetime.now()

    # Relative: "in X hours/days/minutes"
    if when.startswith("in "):
        parts = when[3:].split()
        try:
            amount = int(parts[0])
            unit = parts[1]
            if "min" in unit:
                return now + timedelta(minutes=amount)
            elif "hour" in unit:
                return now + timedelta(hours=amount)
            elif "day" in unit:
                return now + timedelta(days=amount)
            elif "week" in unit:
                return now + timedelta(weeks=amount)
        except Exception:
            pass

    # Named: "tomorrow", "today", "tonight"
    base = now
    if "tomorrow" in when:
        base = now + timedelta(days=1)
    elif "tonight" in when:
        base = now.replace(hour=20, minute=0, second=0)
    elif "next week" in when:
        base = now + timedelta(weeks=1)

    # Time extraction: "3pm", "15:30", "9am"
    import re
    time_match = re.search(r'(\d{1,2})(:(\d{2}))?\s*(am|pm)?', when)
    if time_match:
        hour = int(time_match.group(1))
        minute = int(time_match.group(3) or 0)
        ampm = time_match.group(4)
        if ampm == "pm" and hour < 12:
            hour += 12
        elif ampm == "am" and hour == 12:
            hour = 0
        base = base.replace(hour=hour, minute=minute, second=0)

    # Try direct ISO parse as fallback
    try:
        return datetime.fromisoformat(when)
    except Exception:
        return base


def register(mcp):
    @mcp.tool()
    def add_event(title: str, when: str, notes: str = "") -> str:
        """
        Add an event or reminder to the calendar.

        Args:
            title: Event title
            when: When the event is. Examples: 'tomorrow 3pm', 'in 2 hours', '2026-04-20 14:00', 'tonight'
            notes: Optional notes

        Returns:
            Confirmation with scheduled time
        """
        try:
            dt = _parse_when(when)
            events = _load_calendar()

            event_id = max([e.get("id", 0) for e in events], default=0) + 1
            event = {
                "id": event_id,
                "title": title,
                "when": dt.isoformat(),
                "notes": notes,
                "created": datetime.now().isoformat(),
            }
            events.append(event)
            events.sort(key=lambda e: e["when"])
            _save_calendar(events)

            friendly = dt.strftime("%A, %B %d at %I:%M %p")
            return f"Event #{event_id} added, boss: \"{title}\" on {friendly}"

        except Exception as e:
            return f"Couldn't add event: {str(e)}"

    @mcp.tool()
    def list_events(days_ahead: int = 7) -> str:
        """
        List upcoming events in the calendar.

        Args:
            days_ahead: How many days ahead to look (default 7)

        Returns:
            List of upcoming events
        """
        try:
            events = _load_calendar()
            now = datetime.now()
            cutoff = now + timedelta(days=days_ahead)

            upcoming = []
            for e in events:
                try:
                    dt = datetime.fromisoformat(e["when"])
                    if now <= dt <= cutoff:
                        upcoming.append((dt, e))
                except Exception:
                    continue

            if not upcoming:
                return f"Nothing scheduled in the next {days_ahead} days, boss."

            result = [f"UPCOMING EVENTS ({len(upcoming)} in next {days_ahead} days)\n"]
            for dt, e in upcoming:
                delta = dt - now
                if delta.days > 0:
                    rel = f"in {delta.days}d"
                elif delta.seconds > 3600:
                    rel = f"in {delta.seconds // 3600}h"
                else:
                    rel = f"in {delta.seconds // 60}m"

                result.append(f"#{e['id']} · {dt.strftime('%a %b %d, %I:%M %p')} ({rel})")
                result.append(f"   {e['title']}")
                if e.get("notes"):
                    result.append(f"   Note: {e['notes']}")
                result.append("")

            return "\n".join(result)

        except Exception as e:
            return f"Error listing events: {str(e)}"

    @mcp.tool()
    def remove_event(event_id: int) -> str:
        """
        Remove an event from the calendar by ID.

        Args:
            event_id: The event ID (shown when listing events)

        Returns:
            Confirmation
        """
        try:
            events = _load_calendar()
            removed = None
            new_events = []
            for e in events:
                if e.get("id") == event_id:
                    removed = e
                else:
                    new_events.append(e)

            if not removed:
                return f"No event with ID {event_id}, boss."

            _save_calendar(new_events)
            return f"Removed: \"{removed['title']}\""

        except Exception as e:
            return f"Error: {str(e)}"
