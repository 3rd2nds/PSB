"""people_manager.py — DB-backed people management for PSB.

Manages a `people` table in the PSB database with CRUD operations
and birthday lookups. All data is stored in SQLite — no file I/O.

Usage:
    from psb.tools.people_manager import add_person, get_people, get_person_by_name
"""

from datetime import date, datetime, timedelta

from psb.tools.memory_tools import query_db, execute_db, _DB_PATH


# ── Schema bootstrap ──────────────────────────────────────────────────────────

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS people (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    email       TEXT,
    phone       TEXT,
    birthday    TEXT,          -- ISO format: YYYY-MM-DD
    relationship TEXT,
    notes       TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
)
"""


def _ensure_table() -> None:
    """Create the people table if it doesn't exist."""
    if _DB_PATH.exists():
        execute_db(_CREATE_TABLE)


# ── Public API ────────────────────────────────────────────────────────────────


def add_person(
    name: str,
    email: str | None = None,
    phone: str | None = None,
    birthday: str | None = None,
    relationship: str | None = None,
    notes: str | None = None,
) -> dict:
    """Insert a new person into the people table.

    Returns the created person as a dict (including the new id).
    """
    _ensure_table()
    now = datetime.now().isoformat(timespec="seconds")
    execute_db(
        "INSERT INTO people (name, email, phone, birthday, relationship, notes, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (name, email, phone, birthday, relationship, notes, now, now),
    )
    rows = query_db(
        "SELECT * FROM people WHERE name = ? ORDER BY id DESC LIMIT 1",
        (name,),
    )
    return dict(rows[0]) if rows else {"name": name}


def get_people(
    relationship: str | None = None,
    search: str | None = None,
    limit: int = 50,
) -> list[dict]:
    """Return people with optional filters.

    Args:
        relationship: filter by exact relationship value
        search: case-insensitive substring match on name, email, or notes
        limit: max results (default 50)
    """
    _ensure_table()
    conditions = []
    params: list = []

    if relationship:
        conditions.append("relationship = ?")
        params.append(relationship)
    if search:
        pattern = f"%{search}%"
        conditions.append("(name LIKE ? OR email LIKE ? OR notes LIKE ?)")
        params.extend([pattern, pattern, pattern])

    where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
    params.append(limit)

    rows = query_db(
        f"SELECT * FROM people{where} ORDER BY name LIMIT ?",
        tuple(params),
    )
    return [dict(r) for r in rows]


def get_person_by_name(name: str) -> dict | None:
    """Case-insensitive lookup of a person by name.

    Returns the person dict, or None if not found.
    """
    _ensure_table()
    rows = query_db(
        "SELECT * FROM people WHERE LOWER(name) = LOWER(?) LIMIT 1",
        (name,),
    )
    return dict(rows[0]) if rows else None


def update_person(person_id: int, **kwargs) -> dict | None:
    """Update fields on an existing person by id.

    Accepted kwargs: name, email, phone, birthday, relationship, notes.
    Only provided (non-None) fields are updated.

    Returns the updated person dict, or None if not found.
    """
    _ensure_table()
    allowed = {"name", "email", "phone", "birthday", "relationship", "notes"}
    updates = {k: v for k, v in kwargs.items() if k in allowed and v is not None}

    if not updates:
        rows = query_db("SELECT * FROM people WHERE id = ?", (person_id,))
        return dict(rows[0]) if rows else None

    set_clause = ", ".join(f"{k} = ?" for k in updates)
    params = list(updates.values())
    params.append(datetime.now().isoformat(timespec="seconds"))
    params.append(person_id)

    execute_db(
        f"UPDATE people SET {set_clause}, updated_at = ? WHERE id = ?",
        tuple(params),
    )
    rows = query_db("SELECT * FROM people WHERE id = ?", (person_id,))
    return dict(rows[0]) if rows else None


def get_upcoming_birthdays(days: int = 30) -> list[dict]:
    """Return people with birthdays in the next N days.

    Each result includes: name, birthday, birthday_date (this year),
    days_until, age (if birth year known), relationship.

    Sorted by days_until ascending (soonest first).
    """
    _ensure_table()
    rows = query_db(
        "SELECT id, name, birthday, relationship FROM people WHERE birthday IS NOT NULL",
    )
    today = date.today()
    results = []

    for row in rows:
        bday_str = row["birthday"]
        try:
            bday = date.fromisoformat(bday_str)
            this_year = bday.replace(year=today.year)
            if this_year < today:
                this_year = bday.replace(year=today.year + 1)
            days_until = (this_year - today).days

            if days_until <= days:
                age = None
                if len(bday_str) == 10:  # YYYY-MM-DD → can compute age
                    age = this_year.year - bday.year
                results.append({
                    "id": row["id"],
                    "name": row["name"],
                    "birthday": bday_str,
                    "birthday_date": this_year.isoformat(),
                    "days_until": days_until,
                    "age": age,
                    "relationship": row["relationship"] or "",
                })
        except (ValueError, TypeError):
            continue

    results.sort(key=lambda p: p["days_until"])
    return results
