#!/usr/bin/env python3
"""
PSB Quickstart — get up and running in 60 seconds.

This script walks through every major PSB feature:
  1. Initialize the database
  2. Log health metrics (mood, energy, sleep)
  3. Create a goal → project → task hierarchy
  4. Create a shopping list with items
  5. Add a person to your contacts
  6. Add a calendar event
  7. Run the daily briefing

Run:
    python examples/quickstart.py
"""

import sys
from pathlib import Path
from datetime import date, timedelta

# Ensure the PSB package is importable when running from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main():
    # ── 1. Initialize the database ───────────────────────────────────────────
    print("=" * 60)
    print("  PSB Quickstart")
    print("=" * 60)

    from psb.db import init_db
    conn = init_db()  # Creates tables if they don't already exist
    conn.close()

    # ── 2. Log health metrics ────────────────────────────────────────────────
    print("\n📊 Logging health data...")

    from psb.tools.health_data import log_health, get_health_summary

    row_id = log_health(mood=7, energy=6, sleep_hours=7.5)
    print(f"  ✓ Health check-in logged (id={row_id}): mood=7, energy=6, sleep=7.5h")

    # Log food and exercise too
    from psb.tools.health_data import insert_food_entry, insert_exercise_entry

    food_id = insert_food_entry("Oatmeal with berries", type="meal", tags=["healthy", "breakfast"])
    print(f"  ✓ Food entry logged (id={food_id}): Oatmeal with berries")

    exercise_id = insert_exercise_entry("Morning walk", duration_minutes=30, tags=["cardio"])
    print(f"  ✓ Exercise entry logged (id={exercise_id}): 30 min walk")

    summary = get_health_summary(days=7)
    print(f"  → 7-day summary: {summary}")

    # ── 3. Create goal → project → task hierarchy ────────────────────────────
    print("\n🎯 Creating items (goal → project → task)...")

    from psb.tools.task_data import create_goal, create_project, create_task, get_goals

    goal_id = create_goal(
        "Learn Spanish",
        description="Reach B1 conversational level",
        category="learning",
        target_date=(date.today() + timedelta(days=180)).isoformat(),
        tags=["language", "personal-growth"],
    )
    print(f"  ✓ Goal created (id={goal_id}): Learn Spanish")

    project_id = create_project(
        "Duolingo streak",
        goal_id=goal_id,
        description="Complete 30-day streak on Duolingo",
        category="learning",
    )
    print(f"  ✓ Project created (id={project_id}): Duolingo streak → Goal #{goal_id}")

    task_id = create_task(
        "Complete Duolingo lesson today",
        project_id=project_id,
        priority=4,
        mental_effort="low",
        due_date=date.today().isoformat(),
    )
    print(f"  ✓ Task created (id={task_id}): Complete Duolingo lesson → Project #{project_id}")

    goals = get_goals()
    print(f"  → Active goals: {len(goals)}")

    # ── 4. Create a list with items ──────────────────────────────────────────
    print("\n📝 Creating a shopping list...")

    from psb.tools.list_data import insert_list, insert_item, get_items

    list_id = insert_list("Weekly Groceries", category="groceries", list_type="shopping")
    print(f"  ✓ List created (id={list_id}): Weekly Groceries")

    items_to_add = [
        ("Bananas", "1 bunch", 2),
        ("Oat milk", "1 carton", 3),
        ("Chicken breast", "500g", 1),   # priority 1 = urgent
        ("Dark chocolate", "1 bar", 4),  # priority 4 = low
    ]
    for content, quantity, priority in items_to_add:
        item_id = insert_item(list_id, content, quantity=quantity, priority=priority)
        print(f"  ✓ Added item (id={item_id}): {content} ({quantity})")

    pending = get_items(list_id, status="pending")
    print(f"  → {len(pending)} pending items (sorted by priority)")

    # ── 5. Add a person ──────────────────────────────────────────────────────
    print("\n👤 Adding a contact...")

    from psb.tools.people_manager import add_person, get_upcoming_birthdays

    person = add_person(
        name="Alice Kim",
        email="alice@example.com",
        birthday="1995-08-15",
        relationship="friend",
        notes="Met at the language exchange meetup",
    )
    print(f"  ✓ Person added: {person.get('name')} (id={person.get('id')})")

    birthdays = get_upcoming_birthdays(days=365)
    print(f"  → Upcoming birthdays (next year): {len(birthdays)}")

    # ── 6. Add a calendar event ──────────────────────────────────────────────
    print("\n📅 Adding a calendar event...")

    from psb.tools.event_data import insert_event, get_events_today

    event_id = insert_event(
        title="Spanish study group",
        date_str=date.today().isoformat(),
        time_str="18:00",
        end_time="19:30",
        description="Weekly conversation practice",
        category="learning",
        location="City Library",
        people=["Alice Kim"],
    )
    print(f"  ✓ Event created (id={event_id}): Spanish study group @ 18:00")

    today_events = get_events_today()
    print(f"  → Events today: {len(today_events)}")

    # ── 7. Run the daily briefing ────────────────────────────────────────────
    print("\n🌅 Generating daily briefing...")

    from psb.tools.briefing import daily_briefing

    briefing = daily_briefing()
    print(f"\n  {briefing['greeting']}")
    print(f"  • Events today:         {len(briefing['today_events'])}")
    print(f"  • Events this week:     {briefing['week_event_count']}")
    print(f"  • Health logged today:  {briefing['has_health_today']}")
    print(f"  • Active goals:         {briefing['active_goals']}")
    print(f"  • Tasks due this week:  {len(briefing['due_tasks'])}")
    print(f"  • Upcoming birthdays:   {len(briefing['upcoming_birthdays'])}")
    if briefing.get("top_suggestion"):
        print(f"  💡 {briefing['top_suggestion']}")

    # ── Done ─────────────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  ✅ Quickstart complete! Your PSB database is ready.")
    print("=" * 60)
    print("\nNext steps:")
    print("  • Start the API:   uvicorn psb.api:app --reload")
    print("  • Use the CLI:     psb --help")
    print("  • Explore docs:    http://localhost:8000/docs")


if __name__ == "__main__":
    main()
