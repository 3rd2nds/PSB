"""event_data.py — DB access for the events table.

All reads/writes for the social/calendar domain. Follows the same pattern
as goal_data.py and list_data.py: thin SQL wrappers only. No business logic.
The events table is sensitive: contains dates, locations, and people's names.
"""

import json
import pathlib
from datetime import datetime, date, timedelta

from psb.tools.memory_tools import _DB_PATH, query_db, execute_db


def _deserialize_event(row: dict) -> dict:
    """Convert JSON-string fields back to Python objects (in-place).
    people and recurring are stored as JSON strings in SQLite."""
    row["people"] = json.loads(row["people"]) if row.get("people") else []
    row["recurring"] = json.loads(row["recurring"]) if row.get("recurring") else None
    return row


# ── Writes ────────────────────────────────────────────────────────────────────

def insert_event(
    title: str,
    date_str: str,
    time_str: str = None,
    end_time: str = None,
    description: str = None,
    category: str = None,
    location: str = None,
    people: list = None,
    recurring: dict = None,
    external_id: str = None,
    external_source: str = None,
    db_path: pathlib.Path = None,
) -> int:
    """Insert a new event and return its id.
    date_str: ISO date "YYYY-MM-DD". time_str: "HH:MM" or None.
    recurring: dict like {"frequency": "yearly"} or None."""
    now = datetime.now().isoformat()
    return execute_db(
        "INSERT INTO events"
        " (title, description, date, time, end_time, recurring, category,"
        "  location, people, external_id, external_source, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            title, description, date_str, time_str, end_time,
            json.dumps(recurring) if recurring else None,
            category, location,
            json.dumps(people or []),
            external_id, external_source, now, now,
        ),
        db_path or _DB_PATH,
    )


def upsert_event_from_external(
    external_id: str,
    external_source: str,
    title: str,
    date_str: str,
    time_str: str = None,
    end_time: str = None,
    description: str = None,
    location: str = None,
    people: list = None,
    db_path: pathlib.Path = None,
) -> tuple[dict, bool]:
    """Insert or update an event from an external source (e.g. Google Calendar).
    Returns (event_dict, was_new). Uses external_id + external_source as the key.
    'was_new' is True if this is a new insert, False if it was an update."""
    path = db_path or _DB_PATH
    existing = get_event_by_external_id(external_id, external_source, path)
    now = datetime.now().isoformat()

    if existing is None:
        # New event — insert it
        event_id = insert_event(
            title=title, date_str=date_str, time_str=time_str, end_time=end_time,
            description=description, location=location, people=people,
            external_id=external_id, external_source=external_source,
            db_path=path,
        )
        return get_event_by_id(event_id, path), True
    else:
        # Existing event — update fields that may have changed
        execute_db(
            "UPDATE events SET title=?, description=?, date=?, time=?, end_time=?,"
            " location=?, people=?, updated_at=? WHERE id=?",
            (
                title, description, date_str, time_str, end_time,
                location, json.dumps(people or []), now, existing["id"],
            ),
            path,
        )
        return get_event_by_id(existing["id"], path), False


def update_event_external_id(
    event_id: int,
    external_id: str,
    external_source: str,
    db_path: pathlib.Path = None,
) -> None:
    """Store the external_id after pushing a local event to Google Calendar."""
    execute_db(
        "UPDATE events SET external_id=?, external_source=?, updated_at=? WHERE id=?",
        (external_id, external_source, datetime.now().isoformat(), event_id),
        db_path or _DB_PATH,
    )


# ── Reads ─────────────────────────────────────────────────────────────────────

def get_event_by_id(event_id: int, db_path: pathlib.Path = None) -> dict | None:
    """Fetch a single event by id. Returns None if not found."""
    rows = query_db(
        "SELECT * FROM events WHERE id = ?", (event_id,), db_path or _DB_PATH
    )
    return _deserialize_event(rows[0]) if rows else None


def get_event_by_external_id(
    external_id: str,
    external_source: str,
    db_path: pathlib.Path = None,
) -> dict | None:
    """Find an event by its external service ID. Returns None if not found."""
    rows = query_db(
        "SELECT * FROM events WHERE external_id = ? AND external_source = ?",
        (external_id, external_source),
        db_path or _DB_PATH,
    )
    return _deserialize_event(rows[0]) if rows else None


def get_events_by_date_range(
    start_date: str,
    end_date: str,
    db_path: pathlib.Path = None,
) -> list[dict]:
    """Return all events between start_date and end_date (inclusive, ISO dates).
    Ordered by date then time (NULLs last so all-day events sort first)."""
    rows = query_db(
        "SELECT * FROM events WHERE date >= ? AND date <= ?"
        " ORDER BY date ASC, COALESCE(time, '99:99') ASC",
        (start_date, end_date),
        db_path or _DB_PATH,
    )
    return [_deserialize_event(r) for r in rows]


def get_events_today(db_path: pathlib.Path = None) -> list[dict]:
    """Return all events for today. Convenience wrapper."""
    today = date.today().isoformat()
    return get_events_by_date_range(today, today, db_path)


def get_events_this_week(db_path: pathlib.Path = None) -> list[dict]:
    """Return all events for the next 7 days (today through today+6)."""
    today = date.today()
    end = (today + timedelta(days=6)).isoformat()
    return get_events_by_date_range(today.isoformat(), end, db_path)


def get_events_upcoming(days: int = 7, db_path: pathlib.Path = None) -> list[dict]:
    """Return all events for the next N days from today."""
    today = date.today()
    end = (today + timedelta(days=days - 1)).isoformat()
    return get_events_by_date_range(today.isoformat(), end, db_path)


def get_local_only_events(db_path: pathlib.Path = None) -> list[dict]:
    """Return events that have no external_id — not yet pushed to any external calendar."""
    rows = query_db(
        "SELECT * FROM events WHERE external_id IS NULL ORDER BY date ASC",
        (),
        db_path or _DB_PATH,
    )
    return [_deserialize_event(r) for r in rows]
