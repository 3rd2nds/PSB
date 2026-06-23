"""briefing.py — Daily briefing generator for PSB.

Pulls a cross-domain snapshot of everything relevant right now:
  - Calendar: today's events, tomorrow's first event, week count
  - Health: recent check-in status
  - Items: active goals, stale goals, approaching deadlines, due tasks
  - Lists: high-priority pending items, counts across active lists
  - Cross-domain: upcoming birthdays, event-goal connections

All queries hit the single shared PSB database.
Returns structured data only — no formatting.
"""

import sqlite3
from datetime import date, timedelta, datetime

from psb.tools.memory_tools import _DB_PATH
from psb.config import config


def _get_conn():
    """Open a sqlite3 connection with row_factory so rows are dict-like."""
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _greeting() -> str:
    """Return a time-appropriate greeting using the configured user name."""
    hour = datetime.now().hour
    if hour < 12:
        period = "morning"
    elif hour < 17:
        period = "afternoon"
    else:
        period = "evening"
    name = config.full_name
    name_part = f", {name}" if name and name != "User" else ""
    return f"Good {period}{name_part}."


def _upcoming_birthdays(days: int = 7) -> list[dict]:
    """Return people with birthdays in the next N days from the people table.

    Each result: {name, days_until, birthday_date, relationship}
    """
    today = date.today()
    results = []
    try:
        conn = _get_conn()
        rows = conn.execute(
            "SELECT name, birthday, relationship FROM people WHERE birthday IS NOT NULL"
        ).fetchall()
        conn.close()
    except Exception:
        return []

    for row in rows:
        bday_str = row["birthday"]
        if not bday_str:
            continue
        try:
            bday = date.fromisoformat(bday_str)
            this_year = bday.replace(year=today.year)
            if this_year < today:
                this_year = bday.replace(year=today.year + 1)
            days_until = (this_year - today).days
            if days_until <= days:
                results.append({
                    "name": row["name"],
                    "days_until": days_until,
                    "birthday_date": this_year.isoformat(),
                    "relationship": row["relationship"] or "",
                })
        except (ValueError, TypeError):
            continue

    results.sort(key=lambda p: p["days_until"])
    return results


def _goal_event_connections(today_events: list[dict], conn) -> list[dict]:
    """Find active goals whose keywords match today's events.

    Returns connections like:
      {goal_name, event_title, match_reason, goal_id}

    Simple keyword overlap — catches obvious connections.
    """
    if not today_events:
        return []

    try:
        active_goals = conn.execute(
            "SELECT id, name, description, category"
            " FROM items WHERE type = 'goal' AND status = 'active'"
        ).fetchall()
    except Exception:
        return []

    connections = []
    for event in today_events:
        event_words = set(
            w.lower() for w in (event.get("title", "") + " " + (event.get("description") or "")).split()
            if len(w) >= 4
        )
        for goal in active_goals:
            goal_text = " ".join(filter(None, [
                goal["name"], goal["description"] or "",
                goal["category"] or "",
            ])).lower()
            goal_words = {w for w in goal_text.split() if len(w) >= 4}

            shared = event_words & goal_words
            if shared:
                connections.append({
                    "goal_id": goal["id"],
                    "goal_name": goal["name"],
                    "event_title": event.get("title", ""),
                    "match_reason": f"shared keywords: {', '.join(list(shared)[:3])}",
                })
    return connections


def daily_briefing() -> dict:
    """Query all domains and return a comprehensive cross-domain briefing dict.

    Returns these keys (all safe defaults if DB doesn't exist yet):
      greeting            — time-appropriate greeting
      today_events        — events today (list of dicts)
      tomorrow_event      — first event tomorrow (dict or None)
      week_event_count    — count of events this week
      has_health_today    — whether any health log exists for today (bool)
      active_goals        — count of active goals
      stale_goals         — active goals with no update in 7+ days (max 2)
      deadline_goals      — active goals with deadlines in next 14 days
      due_tasks           — tasks due in next 7 days
      high_priority_items — top-3 priority-1 pending items across all lists
      list_summary        — {total_items, active_lists}
      upcoming_birthdays  — people with birthdays in next 7 days
      goal_event_connections — connections between today's events and active goals
      upcoming_events     — events in next 3 days
      top_suggestion      — single most actionable suggestion (str or None)
    """
    greeting = _greeting()

    # Safe defaults (DB not yet initialized)
    if not _DB_PATH.exists():
        return {
            "greeting": greeting,
            "today_events": [], "tomorrow_event": None, "week_event_count": 0,
            "has_health_today": False,
            "active_goals": 0, "stale_goals": [], "deadline_goals": [],
            "due_tasks": [],
            "high_priority_items": [], "list_summary": {"total_items": 0, "active_lists": 0},
            "upcoming_birthdays": [], "goal_event_connections": [],
            "upcoming_events": [], "top_suggestion": None,
        }

    conn = _get_conn()
    try:
        today_str = date.today().isoformat()
        tomorrow_str = (date.today() + timedelta(days=1)).isoformat()
        week_end = (date.today() + timedelta(days=6)).isoformat()

        # ── Calendar ──────────────────────────────────────────────────────────
        today_rows = conn.execute(
            "SELECT * FROM events WHERE date = ? ORDER BY COALESCE(time, '99:99')",
            (today_str,),
        ).fetchall()
        today_events = [dict(r) for r in today_rows]

        tomorrow_row = conn.execute(
            "SELECT * FROM events WHERE date = ? ORDER BY COALESCE(time,'99:99') LIMIT 1",
            (tomorrow_str,),
        ).fetchone()
        tomorrow_event = dict(tomorrow_row) if tomorrow_row else None

        week_count_row = conn.execute(
            "SELECT COUNT(*) FROM events WHERE date >= ? AND date <= ?",
            (today_str, week_end),
        ).fetchone()
        week_event_count = week_count_row[0] if week_count_row else 0

        # ── Health ────────────────────────────────────────────────────────────
        try:
            health_row = conn.execute(
                "SELECT id FROM health_log WHERE date = ? LIMIT 1", (today_str,)
            ).fetchone()
            has_health_today = health_row is not None
        except Exception:
            has_health_today = False

        # ── Items (Goals / Tasks) ─────────────────────────────────────────────
        try:
            count_row = conn.execute(
                "SELECT COUNT(*) FROM items WHERE type = 'goal' AND status = 'active'"
            ).fetchone()
            active_goals = count_row[0] if count_row else 0
        except Exception:
            active_goals = 0

        # Stale goals — no update in 7+ days
        try:
            stale_rows = conn.execute("""
                SELECT id, name FROM items
                WHERE type = 'goal' AND status = 'active'
                  AND (updated_at < date('now', '-7 days') OR updated_at IS NULL)
                LIMIT 2
            """).fetchall()
            stale_goals = [dict(r) for r in stale_rows]
        except Exception:
            stale_goals = []

        # Goals with deadlines in next 14 days
        try:
            deadline_rows = conn.execute(
                "SELECT id, name, target_date FROM items"
                " WHERE type = 'goal' AND status = 'active'"
                "   AND target_date IS NOT NULL"
                "   AND target_date >= ? AND target_date <= date('now', '+14 days')"
                " ORDER BY target_date",
                (today_str,),
            ).fetchall()
            deadline_goals = [dict(r) for r in deadline_rows]
        except Exception:
            deadline_goals = []

        # Tasks due in next 7 days
        try:
            due_rows = conn.execute(
                "SELECT id, name, due_date, priority FROM items"
                " WHERE type = 'task' AND status = 'active'"
                "   AND due_date IS NOT NULL AND due_date <= ?"
                " ORDER BY due_date ASC",
                (week_end,),
            ).fetchall()
            due_tasks = [dict(r) for r in due_rows]
        except Exception:
            due_tasks = []

        # ── Lists ─────────────────────────────────────────────────────────────
        try:
            priority_rows = conn.execute(
                "SELECT li.content, l.name AS list_name, li.priority"
                " FROM list_items li JOIN lists l ON l.id = li.list_id"
                " WHERE li.status = 'pending' AND l.status = 'active' AND li.priority = 1"
                " ORDER BY li.added_at LIMIT 3"
            ).fetchall()
            high_priority_items = [dict(r) for r in priority_rows]
        except Exception:
            high_priority_items = []

        try:
            total_items_row = conn.execute(
                "SELECT COUNT(*) FROM list_items li JOIN lists l ON l.id = li.list_id"
                " WHERE li.status = 'pending' AND l.status = 'active'"
            ).fetchone()
            active_lists_row = conn.execute(
                "SELECT COUNT(*) FROM lists WHERE status = 'active'"
            ).fetchone()
            list_summary = {
                "total_items": total_items_row[0] if total_items_row else 0,
                "active_lists": active_lists_row[0] if active_lists_row else 0,
            }
        except Exception:
            list_summary = {"total_items": 0, "active_lists": 0}

        # ── Cross-domain ──────────────────────────────────────────────────────
        upcoming_birthdays = _upcoming_birthdays(days=7)
        goal_event_connections = _goal_event_connections(today_events, conn)

        # Upcoming events in next 3 days
        try:
            upcoming_rows = conn.execute(
                "SELECT * FROM events WHERE date > ? AND date <= date('now', '+3 days')"
                " ORDER BY date, COALESCE(time, '99:99')",
                (today_str,),
            ).fetchall()
            upcoming_events = [dict(r) for r in upcoming_rows]
        except Exception:
            upcoming_events = []

    finally:
        conn.close()

    # ── Single top suggestion ─────────────────────────────────────────────────
    top_suggestion = None
    if upcoming_birthdays:
        b = upcoming_birthdays[0]
        d = b["days_until"]
        top_suggestion = (
            f"{b['name']}'s birthday is {'tomorrow' if d == 1 else f'in {d} days'} — "
            "good time to plan something."
        )
    elif goal_event_connections:
        c = goal_event_connections[0]
        top_suggestion = (
            f"'{c['event_title']}' today connects to your '{c['goal_name']}' goal"
            " — good moment to make progress."
        )
    elif stale_goals:
        top_suggestion = (
            f"'{stale_goals[0]['name']}' hasn't had any progress in a while. "
            "Today's a good day to revisit it."
        )
    elif due_tasks:
        top_suggestion = (
            f"You have {len(due_tasks)} task(s) due this week. "
            f"Next up: '{due_tasks[0]['name']}'."
        )

    return {
        "greeting": greeting,
        "today_events": today_events,
        "tomorrow_event": tomorrow_event,
        "week_event_count": week_event_count,
        "has_health_today": has_health_today,
        "active_goals": active_goals,
        "stale_goals": stale_goals,
        "deadline_goals": deadline_goals,
        "due_tasks": due_tasks,
        "high_priority_items": high_priority_items,
        "list_summary": list_summary,
        "upcoming_birthdays": upcoming_birthdays,
        "goal_event_connections": goal_event_connections,
        "upcoming_events": upcoming_events,
        "top_suggestion": top_suggestion,
    }
