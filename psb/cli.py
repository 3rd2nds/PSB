"""
PSB CLI — command-line interface for Personal Second Brain.

Usage:
    psb init                    # First-time setup
    psb log health              # Log mood, energy, sleep
    psb log food "pizza"        # Log food
    psb log task "Fix bike"     # Create a task
    psb query tasks             # List tasks
    psb query health            # Recent health logs
    psb briefing                # Daily cross-domain briefing
    psb health-check            # Verify database
"""

import json
import pathlib
from datetime import datetime, date

import click

from psb.config import config


@click.group()
def cli():
    """Personal Second Brain — your personal data substrate."""
    pass


# ── Init ─────────────────────────────────────────────────────────────────────

@cli.command()
@click.option('--db', default=None, help='Custom database path')
@click.option('--demo', is_flag=True, help='Load example data after init')
def init(db, demo):
    """Initialize PSB database and config."""
    if db:
        config.db_path = db

    from psb.setup import setup_wizard
    setup_wizard()

    if demo:
        _load_demo_data()


def _load_demo_data():
    """Populate the database with example data for exploration."""
    from psb.tools.health_data import log_mood, log_energy, log_sleep, insert_food_entry
    from psb.tools.task_data import create_goal, create_project, create_task
    from psb.tools.list_data import insert_list, insert_item
    from psb.tools.event_data import insert_event
    from psb.tools.people_manager import add_person

    today = date.today().isoformat()

    # Health
    log_mood(7, notes="Feeling good today")
    log_energy(6)
    log_sleep(7.5)
    insert_food_entry("oatmeal with berries", type="meal", tags=["healthy", "home-cooked"])
    insert_food_entry("grilled chicken salad", type="meal", tags=["healthy"])

    # Tasks
    g = create_goal("Get healthier", description="Improve overall fitness and diet")
    p = create_project("Morning routine", goal_id=g)
    create_task("Go for a 30-min walk", project_id=p, mental_effort="low")
    create_task("Meal prep for the week", mental_effort="medium", due_date=today)

    # Lists
    l = insert_list("Groceries", category="shopping")
    insert_item(l, "Eggs", priority=1)
    insert_item(l, "Spinach", priority=2)
    insert_item(l, "Chicken breast", priority=1)

    # Events
    insert_event("Doctor appointment", today, time_str="14:00", category="health")

    # People
    add_person("Alice", relationship="friend", birthday="1990-03-15")
    add_person("Bob", relationship="coworker", email="bob@example.com")

    click.echo("\n✓ Demo data loaded (health, tasks, lists, events, people)")


# ── Log Commands ─────────────────────────────────────────────────────────────

@cli.group()
def log():
    """Log data (health, food, task, event)."""
    pass


@log.command()
@click.option('--mood', '-m', type=int, help='Mood rating (1-10)')
@click.option('--energy', '-e', type=int, help='Energy rating (1-10)')
@click.option('--sleep', '-s', type=float, help='Sleep hours')
@click.option('--notes', '-n', type=str, help='Freeform notes')
def health(mood, energy, sleep, notes):
    """Log a health check-in."""
    from psb.tools.health_data import log_health_entry

    if not any([mood, energy, sleep]):
        # Interactive mode
        mood_input = click.prompt('Mood (1-10)', type=int, default=None)
        energy_input = click.prompt('Energy (1-10)', type=int, default=None)
        sleep_input = click.prompt('Sleep hours', type=float, default=None)
        notes_input = click.prompt('Notes (optional)', default='', show_default=False)

        mood = mood_input
        energy = energy_input
        sleep = sleep_input
        notes = notes_input or None

    row_id = log_health_entry(
        mood=mood, energy=energy, sleep_hours=sleep, notes=notes
    )
    click.echo(f"✓ Health logged (row {row_id})")
    if mood:
        click.echo(f"  Mood: {mood}/10")
    if energy:
        click.echo(f"  Energy: {energy}/10")
    if sleep:
        click.echo(f"  Sleep: {sleep}h")


@log.command()
@click.argument('description')
@click.option('--type', '-t', 'food_type',
              type=click.Choice(['meal', 'meal-filler', 'snack', 'sweet', 'fasting']),
              default=None, help='Type of food')
@click.option('--tags', help='Comma-separated tags')
def food(description, food_type, tags):
    """Log a food entry."""
    from psb.tools.health_data import insert_food_entry

    tag_list = [t.strip() for t in tags.split(',')] if tags else []
    row_id = insert_food_entry(description, type=food_type, tags=tag_list)
    click.echo(f"✓ Food logged: {description} (row {row_id})")


@log.command()
@click.argument('name')
@click.option('--project', '-p', type=int, help='Parent project ID')
@click.option('--effort', '-e',
              type=click.Choice(['low', 'medium', 'high']),
              default='medium', help='Mental effort level')
@click.option('--due', '-d', type=str, help='Due date (YYYY-MM-DD)')
@click.option('--priority', type=int, default=3, help='Priority (1-5)')
def task(name, project, effort, due, priority):
    """Create a new task."""
    from psb.tools.task_data import create_task

    row_id = create_task(
        name, project_id=project, mental_effort=effort,
        due_date=due, priority=priority,
    )
    click.echo(f"✓ Task created: {name} (row {row_id})")


@log.command()
@click.argument('title')
@click.argument('event_date')
@click.option('--time', '-t', 'event_time', help='Time (HH:MM)')
@click.option('--category', '-c', help='Category')
@click.option('--location', '-l', help='Location')
def event(title, event_date, event_time, category, location):
    """Create a calendar event."""
    from psb.tools.event_data import insert_event

    row_id = insert_event(
        title, event_date, time_str=event_time,
        category=category, location=location,
    )
    click.echo(f"✓ Event created: {title} on {event_date} (row {row_id})")


@log.command()
@click.option('--notes', '-n', help='Optional context')
def substance(notes):
    """Log substance use."""
    from psb.tools.health_data import log_substance_use

    row_id = log_substance_use(notes=notes)
    click.echo(f"✓ Substance use logged (row {row_id})")


# ── Query Commands ───────────────────────────────────────────────────────────

@cli.group()
def query():
    """Query your data."""
    pass


@query.command(name='health')
@click.option('--days', '-d', default=7, help='Look back N days')
def query_health(days):
    """Show recent health logs."""
    from psb.tools.health_data import get_health_log

    entries = get_health_log(days=days)
    if not entries:
        click.echo("No health entries found.")
        return

    click.echo(f"Health log (last {days} days):\n")
    for e in entries:
        parts = [f"  {e['date']} {e.get('time', '')}"]
        if e.get('mood') is not None:
            parts.append(f"mood={e['mood']}")
        if e.get('energy') is not None:
            parts.append(f"energy={e['energy']}")
        if e.get('sleep_hours') is not None:
            parts.append(f"sleep={e['sleep_hours']}h")
        if e.get('notes'):
            parts.append(f'"{e["notes"]}"')
        click.echo("  ".join(parts))


@query.command(name='tasks')
@click.option('--status', '-s', default='active', help='Filter by status')
@click.option('--type', '-t', 'item_type', default=None,
              type=click.Choice(['goal', 'project', 'task']),
              help='Filter by item type')
def query_tasks(status, item_type):
    """List tasks, projects, or goals."""
    from psb.tools.task_data import get_items

    items = get_items(type=item_type, status=status)
    if not items:
        click.echo("No items found.")
        return

    label = item_type or "item"
    click.echo(f"{len(items)} {label}(s):\n")
    for item in items:
        prefix = {'goal': '🎯', 'project': '📁', 'task': '☐'}.get(item.get('type', ''), '•')
        due = f" (due {item['due_date']})" if item.get('due_date') else ""
        effort = f" [{item.get('mental_effort', '')}]" if item.get('mental_effort') else ""
        click.echo(f"  {prefix} [{item['id']}] {item['name']}{due}{effort}")


@query.command(name='lists')
def query_lists():
    """Show all lists and their item counts."""
    from psb.tools.list_data import get_lists, get_items

    lists = get_lists()
    if not lists:
        click.echo("No lists found.")
        return

    click.echo(f"{len(lists)} list(s):\n")
    for lst in lists:
        items = get_items(lst['id'], status='pending')
        click.echo(f"  📋 [{lst['id']}] {lst['name']} — {len(items)} pending items")


@query.command(name='events')
@click.option('--days', '-d', default=7, help='Look ahead N days')
def query_events(days):
    """Show upcoming events."""
    from psb.tools.event_data import get_events_upcoming

    events = get_events_upcoming(days=days)
    if not events:
        click.echo("No upcoming events.")
        return

    click.echo(f"{len(events)} event(s) in next {days} days:\n")
    for e in events:
        time_str = f" at {e['time']}" if e.get('time') else ""
        loc = f" @ {e['location']}" if e.get('location') else ""
        click.echo(f"  📅 {e['date']}{time_str} — {e['title']}{loc}")


@query.command(name='people')
@click.option('--search', '-s', help='Search by name/email/notes')
def query_people(search):
    """List contacts."""
    from psb.tools.people_manager import get_people

    people = get_people(search=search)
    if not people:
        click.echo("No contacts found.")
        return

    click.echo(f"{len(people)} contact(s):\n")
    for p in people:
        rel = f" ({p['relationship']})" if p.get('relationship') else ""
        bday = f" 🎂 {p['birthday']}" if p.get('birthday') else ""
        click.echo(f"  👤 {p['name']}{rel}{bday}")


@query.command(name='food')
@click.option('--days', '-d', default=7, help='Look back N days')
def query_food(days):
    """Show recent food entries."""
    from psb.tools.health_data import get_food_entries

    entries = get_food_entries(days=days)
    if not entries:
        click.echo("No food entries found.")
        return

    click.echo(f"Food log (last {days} days):\n")
    for e in entries:
        food_type = f" [{e.get('type', '')}]" if e.get('type') else ""
        click.echo(f"  {e['date']} {e.get('time', '')} — {e['description']}{food_type}")


# ── Briefing ─────────────────────────────────────────────────────────────────

@cli.command()
@click.option('--json-output', '-j', is_flag=True, help='Output as JSON')
def briefing(json_output):
    """Generate a daily cross-domain briefing."""
    from psb.tools.briefing import daily_briefing

    b = daily_briefing()

    if json_output:
        click.echo(json.dumps(b, indent=2, default=str))
        return

    click.echo(f"\n{b['greeting']}\n")

    # Events
    if b.get('today_events'):
        click.echo("📅 Today's events:")
        for e in b['today_events']:
            time_str = f" at {e.get('time', '')}" if e.get('time') else ""
            click.echo(f"  • {e['title']}{time_str}")
        click.echo()

    if b.get('tomorrow_event'):
        e = b['tomorrow_event']
        click.echo(f"📅 Tomorrow: {e['title']}")
        click.echo()

    # Health
    status = "✓ checked in" if b.get('has_health_today') else "⚠ no check-in yet"
    click.echo(f"🏥 Health: {status}")
    click.echo()

    # Goals & Tasks
    if b.get('active_goals', 0) > 0:
        click.echo(f"🎯 {b['active_goals']} active goal(s)")
    if b.get('stale_goals'):
        for g in b['stale_goals']:
            click.echo(f"  ⚠ Stale: {g['name']}")
    if b.get('due_tasks'):
        click.echo(f"☐ {len(b['due_tasks'])} task(s) due this week")
    click.echo()

    # Lists
    if b.get('high_priority_items'):
        click.echo("📋 High-priority items:")
        for item in b['high_priority_items']:
            click.echo(f"  • {item['content']} ({item['list_name']})")
        click.echo()

    # Birthdays
    if b.get('upcoming_birthdays'):
        click.echo("🎂 Upcoming birthdays:")
        for bday in b['upcoming_birthdays']:
            click.echo(f"  • {bday['name']} in {bday['days_until']} day(s)")
        click.echo()

    # Top suggestion
    if b.get('top_suggestion'):
        click.echo(f"💡 {b['top_suggestion']}")
        click.echo()


# ── Utilities ────────────────────────────────────────────────────────────────

@cli.command(name='health-check')
def health_check():
    """Check database connection and schema."""
    from psb.db import get_db

    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()

        click.echo(f"✓ Database connected: {config.db_path}")
        click.echo(f"✓ {len(tables)} tables:")
        for t in tables:
            click.echo(f"  • {t}")
    except Exception as e:
        click.echo(f"✗ Database error: {e}")


@cli.command(name='config')
@click.argument('action', type=click.Choice(['show', 'set']))
@click.argument('key', required=False)
@click.argument('value', required=False)
def config_cmd(action, key, value):
    """Show or set configuration values."""
    if action == 'show':
        for k, v in config.to_dict().items():
            click.echo(f"  {k}: {v}")
    elif action == 'set':
        if not key or not value:
            click.echo("Usage: psb config set <key> <value>")
            return
        if hasattr(config, key):
            setattr(config, key, value)
            config.save()
            click.echo(f"✓ {key} = {value}")
        else:
            click.echo(f"✗ Unknown key: {key}")


if __name__ == '__main__':
    cli()
