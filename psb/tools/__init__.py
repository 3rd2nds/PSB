"""
PSB Tools — domain-scoped data access modules.

Each module owns one domain:
  - health_data: mood, energy, sleep, meds, food, exercise, substances
  - task_data: goals, projects, tasks (unified items table)
  - list_data: lists and list items
  - event_data: calendar events
  - people_manager: contacts and relationships
  - briefing: cross-domain daily summaries
  - memory_tools: low-level DB helpers (query_db, execute_db)
"""

# Database helpers
from psb.tools.memory_tools import query_db, execute_db

# Health
from psb.tools.health_data import (
    log_health_entry,
    log_mood,
    log_energy,
    log_sleep,
    log_substance_use,
    get_health_log,
    get_mood_history,
    get_energy_history,
    get_sleep_history,
    get_health_summary,
    insert_food_entry,
    get_food_entries,
    insert_exercise_entry,
    get_exercise_entries,
    get_substance_use_history,
)

# Tasks / Goals / Projects (unified items table)
from psb.tools.task_data import (
    create_item,
    create_goal,
    create_project,
    create_task,
    get_items,
    get_item_by_id,
    get_goals,
    get_projects,
    get_tasks,
    get_due_tasks,
    get_low_effort_tasks,
    update_item,
    complete_item,
    complete_task,
    get_task_completion_history,
)

# Lists
from psb.tools.list_data import (
    insert_list,
    get_lists,
    get_list_by_id,
    get_list_by_name,
    insert_item as insert_list_item,
    get_items as get_list_items,
    update_item_status,
)

# Events
from psb.tools.event_data import (
    insert_event,
    get_event_by_id,
    get_events_by_date_range,
    get_events_today,
    get_events_this_week,
    get_events_upcoming,
)

# People
from psb.tools.people_manager import (
    add_person,
    get_people,
    get_person_by_name,
    update_person,
    get_upcoming_birthdays,
)

# Briefing
from psb.tools.briefing import daily_briefing
