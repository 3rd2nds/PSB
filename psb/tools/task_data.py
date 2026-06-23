"""
task_data.py — PSB Task, Project, and Goal management.

Uses the unified `items` table with a type hierarchy:
  Goal → Project → Task

Each item has a `type` field ('goal', 'project', 'task') and an optional
`parent_id` linking it to a parent item in the hierarchy.

Tags go in `item_tags`, completions in `item_completions`.

Mental effort tags: low | medium | high
Priority levels: 1 (low) to 5 (urgent), default 3
"""

import json
import pathlib
from datetime import datetime, timedelta
from psb.tools.memory_tools import _DB_PATH, query_db, execute_db


# ── Create ───────────────────────────────────────────────────────────────────

def create_item(
    name: str,
    type: str = 'task',
    description: str = None,
    parent_id: int = None,
    category: str = None,
    priority: int = 3,
    mental_effort: str = 'medium',
    is_recurring: bool = False,
    recurrence_days: int = None,
    due_date: str = None,
    target_date: str = None,
    estimated_hours: float = None,
    notes: str = None,
    tags: list = None,
    db_path: pathlib.Path = None,
) -> int:
    """
    Create a goal, project, or task. Returns the new item ID.

    Args:
        name: Item name (required)
        type: 'goal' | 'project' | 'task' (default: 'task')
        description: Optional details
        parent_id: Link to parent item (goal→project, project→task)
        category: Grouping category
        priority: 1 (low) to 5 (urgent), default 3
        mental_effort: 'low' | 'medium' | 'high'
        is_recurring: True for recurring items
        recurrence_days: How often to repeat (e.g., 14 for every 2 weeks)
        due_date: ISO date string (YYYY-MM-DD)
        target_date: Softer target date for goals
        estimated_hours: Estimated time to complete
        notes: Freeform notes
        tags: List of tag strings
    """
    now_ts = datetime.now().isoformat()
    db = db_path or _DB_PATH

    item_id = execute_db(
        """
        INSERT INTO items
        (name, description, type, parent_id, category, status, priority,
         mental_effort, is_recurring, recurrence_days, due_date, target_date,
         estimated_hours, notes, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, 'active', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (name, description, type, parent_id, category, priority,
         mental_effort, int(is_recurring), recurrence_days, due_date,
         target_date, estimated_hours, notes, now_ts, now_ts),
        db,
    )

    if tags:
        for tag in tags:
            execute_db(
                "INSERT INTO item_tags (item_id, tag) VALUES (?, ?)",
                (item_id, tag),
                db,
            )

    return item_id


# Convenience wrappers

def create_goal(name: str, **kwargs) -> int:
    """Create a goal. Accepts same kwargs as create_item."""
    return create_item(name, type='goal', **kwargs)


def create_project(name: str, goal_id: int = None, **kwargs) -> int:
    """Create a project, optionally linked to a goal."""
    return create_item(name, type='project', parent_id=goal_id, **kwargs)


def create_task(name: str, project_id: int = None, **kwargs) -> int:
    """Create a task, optionally linked to a project."""
    return create_item(name, type='task', parent_id=project_id, **kwargs)


# ── Read ─────────────────────────────────────────────────────────────────────

def get_items(
    type: str = None,
    parent_id: int = None,
    status: str = None,
    category: str = None,
    mental_effort: str = None,
    due_soon_days: int = None,
    tags: list = None,
    db_path: pathlib.Path = None,
) -> list[dict]:
    """
    Get items with flexible filtering.

    Args:
        type: Filter by type ('goal', 'project', 'task')
        parent_id: Filter by parent item
        status: Filter by status ('active', 'completed', etc.)
        category: Filter by category
        mental_effort: Filter by effort level
        due_soon_days: Show items due within N days
        tags: Filter by tags (item must have ALL specified tags)
    """
    db = db_path or _DB_PATH

    base_query = """
        SELECT DISTINCT i.*,
               GROUP_CONCAT(it.tag) as tag_list,
               p.name as parent_name
        FROM items i
        LEFT JOIN item_tags it ON i.id = it.item_id
        LEFT JOIN items p ON i.parent_id = p.id
    """

    conditions = []
    params = []

    if type:
        conditions.append("i.type = ?")
        params.append(type)

    if parent_id is not None:
        conditions.append("i.parent_id = ?")
        params.append(parent_id)

    if status:
        conditions.append("i.status = ?")
        params.append(status)

    if category:
        conditions.append("i.category = ?")
        params.append(category)

    if mental_effort:
        conditions.append("i.mental_effort = ?")
        params.append(mental_effort)

    if due_soon_days:
        cutoff = (datetime.now().date() + timedelta(days=due_soon_days)).isoformat()
        conditions.append("i.due_date <= ?")
        params.append(cutoff)

    if tags:
        tag_placeholders = ','.join('?' * len(tags))
        conditions.append(f"""
            i.id IN (
                SELECT item_id FROM item_tags
                WHERE tag IN ({tag_placeholders})
                GROUP BY item_id
                HAVING COUNT(DISTINCT tag) = ?
            )
        """)
        params.extend(tags)
        params.append(len(tags))

    where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    group_clause = " GROUP BY i.id"
    order_clause = " ORDER BY i.priority DESC, i.due_date ASC"

    items = query_db(
        base_query + where_clause + group_clause + order_clause,
        tuple(params),
        db,
    )

    for item in items:
        item['tags'] = item['tag_list'].split(',') if item.get('tag_list') else []
        item.pop('tag_list', None)

    return items


def get_item_by_id(item_id: int, db_path: pathlib.Path = None) -> dict:
    """Get a single item by ID."""
    rows = query_db(
        "SELECT * FROM items WHERE id = ?",
        (item_id,),
        db_path or _DB_PATH,
    )
    return rows[0] if rows else None


def get_goals(status: str = 'active', **kwargs) -> list[dict]:
    """Get goals."""
    return get_items(type='goal', status=status, **kwargs)


def get_projects(goal_id: int = None, status: str = 'active', **kwargs) -> list[dict]:
    """Get projects, optionally filtered by parent goal."""
    return get_items(type='project', parent_id=goal_id, status=status, **kwargs)


def get_tasks(status: str = None, project_id: int = None, **kwargs) -> list[dict]:
    """Get tasks, optionally filtered by parent project."""
    return get_items(type='task', parent_id=project_id, status=status, **kwargs)


def get_due_tasks(days_ahead: int = 7, db_path: pathlib.Path = None) -> list[dict]:
    """Get tasks that are due or overdue within the next N days."""
    return get_items(type='task', status='active', due_soon_days=days_ahead, db_path=db_path)


def get_low_effort_tasks(limit: int = 10, db_path: pathlib.Path = None) -> list[dict]:
    """Get pending tasks tagged as low mental effort."""
    return get_items(
        type='task', status='active', mental_effort='low', db_path=db_path
    )[:limit]


# ── Update ───────────────────────────────────────────────────────────────────

def update_item(
    item_id: int,
    db_path: pathlib.Path = None,
    **fields,
) -> None:
    """
    Update an item's fields.

    Pass any column name as a keyword argument:
        update_item(42, status='completed', notes='Done!')
    """
    if not fields:
        return

    db = db_path or _DB_PATH
    fields['updated_at'] = datetime.now().isoformat()
    set_clause = ', '.join(f'{k} = ?' for k in fields)
    values = list(fields.values()) + [item_id]

    execute_db(
        f"UPDATE items SET {set_clause} WHERE id = ?",
        tuple(values),
        db,
    )


def complete_item(
    item_id: int,
    notes: str = None,
    completed_at: str = None,
    db_path: pathlib.Path = None,
) -> None:
    """
    Mark an item as completed.

    For one-time items: sets status to 'completed' and completed_at.
    For recurring items: logs completion and calculates next due date.
    """
    db = db_path or _DB_PATH
    completion_time = completed_at or datetime.now().isoformat()

    item = get_item_by_id(item_id, db)
    if not item:
        raise ValueError(f"Item {item_id} not found")

    # Log the completion
    execute_db(
        "INSERT INTO item_completions (item_id, completed_at, notes) VALUES (?, ?, ?)",
        (item_id, completion_time, notes),
        db,
    )

    if item.get('is_recurring') and item.get('recurrence_days'):
        # Recurring: update last_completed and calculate next due
        last_date = datetime.fromisoformat(completion_time).date()
        next_due = (last_date + timedelta(days=item['recurrence_days'])).isoformat()

        update_item(item_id, db_path=db,
                     last_completed=completion_time, due_date=next_due)
    else:
        # One-time: mark completed
        update_item(item_id, db_path=db,
                     status='completed', completed_at=completion_time)


# Alias
complete_task = complete_item


# ── History ──────────────────────────────────────────────────────────────────

def get_task_completion_history(
    item_id: int,
    days: int = 90,
    db_path: pathlib.Path = None,
) -> list[dict]:
    """Get completion history for a recurring item."""
    cutoff = (datetime.now().date() - timedelta(days=days)).isoformat()

    return query_db("""
        SELECT ic.*, i.name as item_name
        FROM item_completions ic
        JOIN items i ON ic.item_id = i.id
        WHERE ic.item_id = ? AND date(ic.completed_at) >= ?
        ORDER BY ic.completed_at DESC
    """, (item_id, cutoff), db_path or _DB_PATH)
