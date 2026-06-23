"""
health_data.py — PSB Health Data functions for the health agent.

Functions for health logging (wide table), food entries, and exercise entries.
All DB access goes through memory_tools.py helpers.

WIDE TABLE DESIGN: Each check-in is a single row in health_log with typed columns:
  - mood INTEGER (1-10), energy INTEGER (1-10), sleep_hours REAL (0-24)
  - med_1 INTEGER (0/1), med_2 INTEGER (0/1) — generic medication slots
  - All nullable — a check-in only populates what's relevant.
  - Multiple entries per day supported (intraday tracking).

Imports from memory_tools:
  _DB_PATH  — resolved path to the PSB database
  query_db  — run a SELECT, returns list of dicts
  execute_db — run an INSERT/UPDATE/DELETE, returns lastrowid
"""

import json
import pathlib
from datetime import datetime, timedelta

# Import shared DB helpers and path constants from the foundation layer.
from psb.tools.memory_tools import _DB_PATH, query_db, execute_db


# ── Health Log (Wide Table) ─────────────────────────────────────────────────

def log_health_entry(
    mood: int = None,
    energy: int = None,
    sleep_hours: float = None,
    medications: dict = None,
    notes: str = None,
    date: str = None,
    time: str = None,
    db_path: pathlib.Path = None,
) -> int:
    """
    Log a health check-in. Returns the new row id.

    All metric fields are optional — only non-None values are stored.
    Each call creates one row in health_log.

    mood: 1-10 integer
    energy: 1-10 integer
    sleep_hours: 0-24 decimal hours
    medications: dict of medication columns to values, e.g. {'med_1': 1, 'med_2': 0}
    notes: freeform context
    date: defaults to today (YYYY-MM-DD)
    time: HH:MM format, defaults to current time
    """
    entry_date = date or datetime.now().date().isoformat()
    entry_time = time or datetime.now().strftime("%H:%M")
    now_ts = datetime.now().isoformat()

    meds = medications or {}
    med_1 = meds.get("med_1")
    med_2 = meds.get("med_2")

    return execute_db(
        """
        INSERT INTO health_log
            (date, time, mood, energy, sleep_hours,
             med_1, med_2, notes, created_at)
        VALUES
            (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (entry_date, entry_time, mood, energy, sleep_hours,
         med_1, med_2, notes, now_ts),
        db_path or _DB_PATH,
    )


# ── Convenience wrappers ────────────────────────────────────────────────────

def log_mood(value: int, date: str = None, time: str = None, notes: str = None, db_path: pathlib.Path = None) -> int:
    """Log mood rating (1-10)."""
    return log_health_entry(mood=value, date=date, time=time, notes=notes, db_path=db_path)


def log_energy(value: int, date: str = None, time: str = None, notes: str = None, db_path: pathlib.Path = None) -> int:
    """Log energy rating (1-10)."""
    return log_health_entry(energy=value, date=date, time=time, notes=notes, db_path=db_path)


def log_sleep(hours: float, date: str = None, time: str = None, notes: str = None, db_path: pathlib.Path = None) -> int:
    """Log sleep hours."""
    return log_health_entry(sleep_hours=hours, date=date, time=time, notes=notes, db_path=db_path)


def log_health(
    mood: int = None,
    energy: int = None,
    sleep_hours: float = None,
    date: str = None,
    time: str = None,
    db_path: pathlib.Path = None,
) -> int:
    """
    Log multiple health metrics in a single row.
    Returns the row id.
    """
    return log_health_entry(
        mood=mood, energy=energy, sleep_hours=sleep_hours,
        date=date, time=time, db_path=db_path,
    )


def log_substance_use(
    substance_name: str = "substance_use",
    date: str = None,
    time: str = None,
    notes: str = None,
    db_path: pathlib.Path = None,
) -> int:
    """
    Log substance use. Creates a row in health_log with the given substance column set to 1.
    Returns the row id.

    substance_name: column name for the substance (default 'substance_use')
    date: defaults to today (YYYY-MM-DD)
    time: HH:MM format, defaults to current time
    notes: optional context (reason, effects, etc.)
    """
    entry_date = date or datetime.now().date().isoformat()
    entry_time = time or datetime.now().strftime("%H:%M")
    now_ts = datetime.now().isoformat()

    return execute_db(
        f"""
        INSERT INTO health_log (date, time, {substance_name}, notes, created_at)
        VALUES (?, ?, 1, ?, ?)
        """,
        (entry_date, entry_time, notes, now_ts),
        db_path or _DB_PATH,
    )


# ── Query functions ─────────────────────────────────────────────────────────

def get_health_log(
    days: int = 7,
    date: str = None,
    db_path: pathlib.Path = None,
) -> list[dict]:
    """
    Get health log entries with flexible filtering.

    date: specific date YYYY-MM-DD (overrides days filter)
    days: last N days (default 7)

    Returns newest first.
    """
    conditions = []
    params = []

    if date:
        conditions.append("date = ?")
        params.append(date)
    elif days is not None:
        cutoff = (datetime.now().date() - timedelta(days=days)).isoformat()
        conditions.append("date >= ?")
        params.append(cutoff)

    where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""

    return query_db(
        f"SELECT * FROM health_log{where_clause} ORDER BY date DESC, time DESC, created_at DESC",
        tuple(params),
        db_path or _DB_PATH,
    )


def get_mood_history(days: int = 7, db_path: pathlib.Path = None) -> list[dict]:
    """Get entries that have mood data from last N days."""
    cutoff = (datetime.now().date() - timedelta(days=days)).isoformat()
    return query_db(
        "SELECT date, time, mood, notes FROM health_log WHERE mood IS NOT NULL AND date >= ? ORDER BY date DESC, time DESC",
        (cutoff,), db_path or _DB_PATH,
    )


def get_energy_history(days: int = 7, db_path: pathlib.Path = None) -> list[dict]:
    """Get entries that have energy data from last N days."""
    cutoff = (datetime.now().date() - timedelta(days=days)).isoformat()
    return query_db(
        "SELECT date, time, energy, notes FROM health_log WHERE energy IS NOT NULL AND date >= ? ORDER BY date DESC, time DESC",
        (cutoff,), db_path or _DB_PATH,
    )


def get_sleep_history(days: int = 7, db_path: pathlib.Path = None) -> list[dict]:
    """Get entries that have sleep data from last N days."""
    cutoff = (datetime.now().date() - timedelta(days=days)).isoformat()
    return query_db(
        "SELECT date, time, sleep_hours, notes FROM health_log WHERE sleep_hours IS NOT NULL AND date >= ? ORDER BY date DESC, time DESC",
        (cutoff,), db_path or _DB_PATH,
    )


def get_health_summary(days: int = 7, db_path: pathlib.Path = None) -> dict:
    """
    Get aggregated health metrics for the last N days.

    Returns averages, counts, min/max by metric.
    """
    cutoff = (datetime.now().date() - timedelta(days=days)).isoformat()

    rows = query_db("""
        SELECT
            COUNT(mood) as mood_count,
            AVG(mood) as mood_avg,
            MIN(mood) as mood_min,
            MAX(mood) as mood_max,
            COUNT(energy) as energy_count,
            AVG(energy) as energy_avg,
            MIN(energy) as energy_min,
            MAX(energy) as energy_max,
            COUNT(sleep_hours) as sleep_count,
            AVG(sleep_hours) as sleep_avg,
            MIN(sleep_hours) as sleep_min,
            MAX(sleep_hours) as sleep_max
        FROM health_log
        WHERE date >= ?
    """, (cutoff,), db_path or _DB_PATH)

    if not rows:
        return {}

    r = rows[0]
    summary = {}
    for metric in ['mood', 'energy', 'sleep']:
        key = 'sleep_hours' if metric == 'sleep' else metric
        count = r[f'{metric}_count']
        if count and count > 0:
            summary[key] = {
                'count': count,
                'average': round(r[f'{metric}_avg'], 1) if r[f'{metric}_avg'] else None,
                'min_value': r[f'{metric}_min'],
                'max_value': r[f'{metric}_max'],
            }
    return summary


# ── Food Entries ────────────────────────────────────────────────────────────

def insert_food_entry(
    description: str,
    time: str = None,
    type: str = None,
    tags: list = None,
    date: str = None,
    db_path: pathlib.Path = None,
) -> int:
    """
    Insert a food entry. Returns the new row id.

    description: what was eaten (required)
    time: HH:MM format, defaults to current time
    type: meal | meal-filler | snack | sweet | fasting | None
    tags: optional list of strings
    date: defaults to today (YYYY-MM-DD)
    """
    entry_date = date or datetime.now().date().isoformat()
    entry_time = time or datetime.now().strftime("%H:%M")
    now_ts = datetime.now().isoformat()

    return execute_db(
        """
        INSERT INTO food_entries
            (date, time, description, type, tags, created_at)
        VALUES
            (?, ?, ?, ?, ?, ?)
        """,
        (entry_date, entry_time, description, type, json.dumps(tags or []), now_ts),
        db_path or _DB_PATH,
    )


def get_food_entries(
    days: int = None,
    date: str = None,
    db_path: pathlib.Path = None,
) -> list[dict]:
    """
    Get food entries. Filter by specific date or last N days.
    Returns newest first, with tags parsed from JSON.
    """
    conditions = []
    params = []

    if date:
        conditions.append("date = ?")
        params.append(date)
    elif days is not None:
        cutoff = (datetime.now().date() - timedelta(days=days)).isoformat()
        conditions.append("date >= ?")
        params.append(cutoff)

    where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""

    entries = query_db(
        f"SELECT * FROM food_entries{where_clause} ORDER BY date DESC, time DESC",
        tuple(params),
        db_path or _DB_PATH,
    )

    # Parse JSON tags
    for entry in entries:
        entry['tags'] = json.loads(entry['tags'] or '[]')

    return entries


# ── Exercise Entries ────────────────────────────────────────────────────────

def insert_exercise_entry(
    description: str,
    duration_minutes: int = None,
    tags: list = None,
    date: str = None,
    time: str = None,
    db_path: pathlib.Path = None,
) -> int:
    """
    Insert an exercise entry. Returns the new row id.

    description: activity type (e.g., "walk", "gym", "yoga")
    duration_minutes: optional duration
    tags: optional list of strings
    date: defaults to today (YYYY-MM-DD)
    time: HH:MM format, defaults to current time
    """
    entry_date = date or datetime.now().date().isoformat()
    entry_time = time or datetime.now().strftime("%H:%M")
    now_ts = datetime.now().isoformat()

    return execute_db(
        """
        INSERT INTO exercise_entries
            (date, time, description, duration_minutes, tags, created_at)
        VALUES
            (?, ?, ?, ?, ?, ?)
        """,
        (entry_date, entry_time, description, duration_minutes, json.dumps(tags or []), now_ts),
        db_path or _DB_PATH,
    )


def get_exercise_entries(
    days: int = None,
    date: str = None,
    db_path: pathlib.Path = None,
) -> list[dict]:
    """
    Get exercise entries. Filter by specific date or last N days.
    Returns newest first, with tags parsed from JSON.
    """
    conditions = []
    params = []

    if date:
        conditions.append("date = ?")
        params.append(date)
    elif days is not None:
        cutoff = (datetime.now().date() - timedelta(days=days)).isoformat()
        conditions.append("date >= ?")
        params.append(cutoff)

    where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""

    entries = query_db(
        f"SELECT * FROM exercise_entries{where_clause} ORDER BY date DESC, time DESC",
        tuple(params),
        db_path or _DB_PATH,
    )

    # Parse JSON tags
    for entry in entries:
        entry['tags'] = json.loads(entry['tags'] or '[]')

    return entries


def get_substance_use_history(
    days: int = 7,
    substance_name: str = "substance_use",
    db_path: pathlib.Path = None,
) -> list[dict]:
    """
    Get substance use history from last N days.
    Returns entries ordered by date/time (newest first).

    substance_name: column name to filter on (default 'substance_use')
    """
    cutoff = (datetime.now().date() - timedelta(days=days)).isoformat()
    return query_db(
        f"SELECT id, date, time, notes FROM health_log WHERE {substance_name} = 1 AND date >= ? ORDER BY date DESC, time DESC",
        (cutoff,), db_path or _DB_PATH,
    )
