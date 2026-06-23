"""list_data.py — DB access for the lists and list_items tables.

All reads/writes for the assets domain. Follows the same pattern as
goal_data.py: every function here is a thin SQL wrapper. No business
logic lives here. No agent ever calls sqlite3 directly.
"""

import json
import pathlib
from datetime import datetime

from psb.tools.memory_tools import _DB_PATH, query_db, execute_db

# Valid status values for lists and items — used to prevent typos in queries.
_VALID_LIST_STATUSES = {"active", "archived"}
_VALID_ITEM_STATUSES = {"pending", "purchased", "removed"}


def _deserialize_tags(row: dict) -> dict:
    """Convert the tags JSON string back to a Python list (in-place).
    SQLite stores tags as '["tag1","tag2"]' — we want a real Python list."""
    row["tags"] = json.loads(row["tags"]) if row.get("tags") else []
    return row


# ── List CRUD ─────────────────────────────────────────────────────────────────

def insert_list(
    name: str,
    category: str,
    list_type: str = "shopping",
    db_path: pathlib.Path = None,
) -> int:
    """Create a new list and return its id.
    list_type: shopping | wish | reference | checklist"""
    now = datetime.now().isoformat()
    return execute_db(
        "INSERT INTO lists (name, category, list_type, status, created_at, updated_at)"
        " VALUES (?, ?, ?, 'active', ?, ?)",
        (name, category, list_type, now, now),
        db_path or _DB_PATH,
    )


def get_list_by_id(list_id: int, db_path: pathlib.Path = None) -> dict | None:
    """Fetch a list by id. Returns None if not found."""
    rows = query_db(
        "SELECT * FROM lists WHERE id = ?", (list_id,), db_path or _DB_PATH
    )
    return rows[0] if rows else None


def get_list_by_name(name: str, db_path: pathlib.Path = None) -> dict | None:
    """Fetch a list by name (case-insensitive). Returns None if not found."""
    rows = query_db(
        "SELECT * FROM lists WHERE LOWER(name) = LOWER(?)",
        (name,),
        db_path or _DB_PATH,
    )
    return rows[0] if rows else None


def get_lists(
    category: str = None,
    list_type: str = None,
    status: str = "active",
    db_path: pathlib.Path = None,
) -> list[dict]:
    """Return lists with optional filters. Default: all active lists.
    Ordered by category then name."""
    sql = "SELECT * FROM lists WHERE status = ?"
    params: list = [status]
    if category:
        sql += " AND category = ?"
        params.append(category)
    if list_type:
        sql += " AND list_type = ?"
        params.append(list_type)
    sql += " ORDER BY category, name"
    return query_db(sql, tuple(params), db_path or _DB_PATH)


# ── Item CRUD ─────────────────────────────────────────────────────────────────

def insert_item(
    list_id: int,
    content: str,
    quantity: str = None,
    priority: int = 3,
    notes: str = None,
    tags: list = None,
    estimated_price: float = None,
    store: str = None,
    db_path: pathlib.Path = None,
) -> int:
    """Add an item to a list. Returns the new item's id.
    priority: 1=urgent, 2=soon, 3=normal, 4=low, 5=whenever
    estimated_price and store are nullable — unknown values are fine."""
    tags_json = json.dumps(tags or [])  # store tags as JSON array string
    now = datetime.now().isoformat()
    return execute_db(
        "INSERT INTO list_items"
        " (list_id, content, quantity, status, priority, added_at, notes, tags,"
        "  estimated_price, store)"
        " VALUES (?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?)",
        (list_id, content, quantity, priority, now, notes, tags_json,
         estimated_price, store),
        db_path or _DB_PATH,
    )


def get_item_by_id(item_id: int, db_path: pathlib.Path = None) -> dict | None:
    """Fetch a single item by id. Returns None if not found."""
    rows = query_db(
        "SELECT * FROM list_items WHERE id = ?", (item_id,), db_path or _DB_PATH
    )
    return _deserialize_tags(rows[0]) if rows else None


def update_item_status(
    item_id: int,
    new_status: str,
    db_path: pathlib.Path = None,
) -> bool:
    """Change an item's status (pending → purchased or removed).
    Sets completed_at when marking purchased. Returns False if not found."""
    if new_status not in _VALID_ITEM_STATUSES:
        raise ValueError(
            f"Invalid status '{new_status}'. Must be one of: {sorted(_VALID_ITEM_STATUSES)}"
        )
    path = db_path or _DB_PATH
    if get_item_by_id(item_id, path) is None:
        return False
    now = datetime.now().isoformat()
    # completed_at only makes sense when an item is done (purchased or removed)
    completed_at = now if new_status != "pending" else None
    execute_db(
        "UPDATE list_items SET status = ?, completed_at = ? WHERE id = ?",
        (new_status, completed_at, item_id),
        path,
    )
    return True


def get_items(
    list_id: int,
    status: str = "pending",
    db_path: pathlib.Path = None,
) -> list[dict]:
    """Return items for a list, filtered by status. Default: pending only.
    Ordered by priority ASC (1=urgent first), then added_at ASC."""
    rows = query_db(
        "SELECT * FROM list_items WHERE list_id = ? AND status = ?"
        " ORDER BY priority ASC, added_at ASC",
        (list_id, status),
        db_path or _DB_PATH,
    )
    return [_deserialize_tags(r) for r in rows]


def get_lists_by_categories(
    categories: list[str],
    db_path: pathlib.Path = None,
) -> list[dict]:
    """Return all active lists whose category is in the provided list.
    Used by contextual retrieval to pull matching lists in one query."""
    if not categories:
        return []
    # Build a parameterized IN clause — one ? per category.
    placeholders = ", ".join("?" for _ in categories)
    return query_db(
        f"SELECT * FROM lists WHERE status = 'active' AND category IN ({placeholders})"
        " ORDER BY category, name",
        tuple(categories),
        db_path or _DB_PATH,
    )


def get_pending_items_by_tag(
    tag: str,
    db_path: pathlib.Path = None,
) -> list[dict]:
    """Return all pending items across all lists that contain a specific tag.
    Uses SQLite's LIKE on the JSON string — good enough for single-user scale."""
    rows = query_db(
        "SELECT li.*, l.name AS list_name, l.category AS list_category"
        " FROM list_items li JOIN lists l ON li.list_id = l.id"
        " WHERE li.status = 'pending' AND li.tags LIKE ?",
        (f'%"{tag}"%',),
        db_path or _DB_PATH,
    )
    return [_deserialize_tags(r) for r in rows]
