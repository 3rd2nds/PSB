"""
PSB REST API — FastAPI layer over PSB tools.

Run with:
    uvicorn psb.api:app --host 0.0.0.0 --port 8000 --reload

Or:
    python -m psb.api
"""

from datetime import date, datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(
    title="Personal Second Brain",
    description="REST API for your personal data substrate — health, tasks, goals, lists, events, people.",
    version="0.1.0",
)


# ── Pydantic Models ──────────────────────────────────────────────────────────

class HealthLogRequest(BaseModel):
    mood: Optional[int] = Field(None, ge=1, le=10)
    energy: Optional[int] = Field(None, ge=1, le=10)
    sleep_hours: Optional[float] = Field(None, ge=0, le=24)
    medications: Optional[dict] = None
    notes: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None


class FoodEntryRequest(BaseModel):
    description: str
    type: Optional[str] = None
    tags: Optional[list[str]] = []
    date: Optional[str] = None
    time: Optional[str] = None


class ExerciseEntryRequest(BaseModel):
    description: str
    duration_minutes: Optional[int] = None
    tags: Optional[list[str]] = []
    date: Optional[str] = None
    time: Optional[str] = None


class ItemRequest(BaseModel):
    name: str
    type: str = "task"
    description: Optional[str] = None
    parent_id: Optional[int] = None
    category: Optional[str] = None
    priority: int = 3
    mental_effort: str = "medium"
    is_recurring: bool = False
    recurrence_days: Optional[int] = None
    due_date: Optional[str] = None
    target_date: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[list[str]] = None


class ItemUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[int] = None
    mental_effort: Optional[str] = None
    due_date: Optional[str] = None
    notes: Optional[str] = None


class EventRequest(BaseModel):
    title: str
    date: str
    time: Optional[str] = None
    end_time: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    location: Optional[str] = None
    people: Optional[list[str]] = None


class PersonRequest(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    birthday: Optional[str] = None
    relationship: Optional[str] = None
    notes: Optional[str] = None


class SubstanceLogRequest(BaseModel):
    notes: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None


# ── Health Endpoints ─────────────────────────────────────────────────────────

@app.post("/api/v1/health/log", tags=["health"])
def log_health(req: HealthLogRequest):
    """Log a health check-in (mood, energy, sleep, meds, notes)."""
    from psb.tools.health_data import log_health_entry
    row_id = log_health_entry(
        mood=req.mood, energy=req.energy, sleep_hours=req.sleep_hours,
        medications=req.medications, notes=req.notes,
        date=req.date, time=req.time,
    )
    return {"id": row_id, "status": "logged"}


@app.get("/api/v1/health/history", tags=["health"])
def health_history(
    days: int = Query(7, ge=1, le=365),
    date: Optional[str] = None,
):
    """Get health log entries."""
    from psb.tools.health_data import get_health_log
    return get_health_log(days=days, date=date)


@app.get("/api/v1/health/summary", tags=["health"])
def health_summary(days: int = Query(7, ge=1, le=365)):
    """Get aggregated health metrics (averages, min/max)."""
    from psb.tools.health_data import get_health_summary
    return get_health_summary(days=days)


@app.post("/api/v1/health/food", tags=["health"])
def log_food(req: FoodEntryRequest):
    """Log a food entry."""
    from psb.tools.health_data import insert_food_entry
    row_id = insert_food_entry(
        req.description, type=req.type, tags=req.tags,
        date=req.date, time=req.time,
    )
    return {"id": row_id, "status": "logged"}


@app.get("/api/v1/health/food", tags=["health"])
def food_history(days: int = Query(7, ge=1, le=365)):
    """Get food entries."""
    from psb.tools.health_data import get_food_entries
    return get_food_entries(days=days)


@app.post("/api/v1/health/exercise", tags=["health"])
def log_exercise(req: ExerciseEntryRequest):
    """Log an exercise entry."""
    from psb.tools.health_data import insert_exercise_entry
    row_id = insert_exercise_entry(
        req.description, duration_minutes=req.duration_minutes,
        tags=req.tags, date=req.date, time=req.time,
    )
    return {"id": row_id, "status": "logged"}


@app.post("/api/v1/health/substance", tags=["health"])
def log_substance(req: SubstanceLogRequest):
    """Log substance use."""
    from psb.tools.health_data import log_substance_use
    row_id = log_substance_use(
        notes=req.notes, date=req.date, time=req.time,
    )
    return {"id": row_id, "status": "logged"}


# ── Items (Goals/Projects/Tasks) ─────────────────────────────────────────────

@app.get("/api/v1/items", tags=["items"])
def list_items(
    type: Optional[str] = None,
    status: Optional[str] = "active",
    category: Optional[str] = None,
    parent_id: Optional[int] = None,
):
    """List items (goals, projects, tasks) with filters."""
    from psb.tools.task_data import get_items
    return get_items(type=type, status=status, category=category, parent_id=parent_id)


@app.post("/api/v1/items", tags=["items"])
def create_item(req: ItemRequest):
    """Create a new item (goal, project, or task)."""
    from psb.tools.task_data import create_item as _create
    row_id = _create(
        name=req.name, type=req.type, description=req.description,
        parent_id=req.parent_id, category=req.category,
        priority=req.priority, mental_effort=req.mental_effort,
        is_recurring=req.is_recurring, recurrence_days=req.recurrence_days,
        due_date=req.due_date, target_date=req.target_date,
        notes=req.notes, tags=req.tags,
    )
    return {"id": row_id, "status": "created"}


@app.get("/api/v1/items/{item_id}", tags=["items"])
def get_item(item_id: int):
    """Get a single item by ID."""
    from psb.tools.task_data import get_item_by_id
    item = get_item_by_id(item_id)
    if not item:
        raise HTTPException(404, f"Item {item_id} not found")
    return item


@app.patch("/api/v1/items/{item_id}", tags=["items"])
def update_item(item_id: int, req: ItemUpdateRequest):
    """Update an item's fields."""
    from psb.tools.task_data import update_item as _update, get_item_by_id
    fields = {k: v for k, v in req.model_dump().items() if v is not None}
    if not fields:
        raise HTTPException(400, "No fields to update")
    _update(item_id, **fields)
    return get_item_by_id(item_id)


@app.post("/api/v1/items/{item_id}/complete", tags=["items"])
def complete_item(item_id: int, notes: Optional[str] = None):
    """Mark an item as completed."""
    from psb.tools.task_data import complete_item as _complete
    _complete(item_id, notes=notes)
    return {"id": item_id, "status": "completed"}


# ── Lists ────────────────────────────────────────────────────────────────────

@app.get("/api/v1/lists", tags=["lists"])
def get_lists():
    """Get all lists."""
    from psb.tools.list_data import get_lists as _get
    return _get()


@app.get("/api/v1/lists/{list_id}/items", tags=["lists"])
def get_list_items(list_id: int, status: Optional[str] = "pending"):
    """Get items in a list."""
    from psb.tools.list_data import get_items
    return get_items(list_id, status=status)


# ── Events ───────────────────────────────────────────────────────────────────

@app.get("/api/v1/events", tags=["events"])
def get_events(days: int = Query(7, ge=1, le=365)):
    """Get upcoming events."""
    from psb.tools.event_data import get_events_upcoming
    return get_events_upcoming(days=days)


@app.post("/api/v1/events", tags=["events"])
def create_event(req: EventRequest):
    """Create a calendar event."""
    from psb.tools.event_data import insert_event
    row_id = insert_event(
        req.title, req.date, time_str=req.time,
        end_time=req.end_time, description=req.description,
        category=req.category, location=req.location,
        people=req.people,
    )
    return {"id": row_id, "status": "created"}


@app.get("/api/v1/events/today", tags=["events"])
def today_events():
    """Get today's events."""
    from psb.tools.event_data import get_events_today
    return get_events_today()


# ── People ───────────────────────────────────────────────────────────────────

@app.get("/api/v1/people", tags=["people"])
def list_people(
    search: Optional[str] = None,
    relationship: Optional[str] = None,
):
    """List contacts."""
    from psb.tools.people_manager import get_people
    return get_people(search=search, relationship=relationship)


@app.post("/api/v1/people", tags=["people"])
def create_person(req: PersonRequest):
    """Add a person."""
    from psb.tools.people_manager import add_person
    return add_person(
        name=req.name, email=req.email, phone=req.phone,
        birthday=req.birthday, relationship=req.relationship,
        notes=req.notes,
    )


@app.get("/api/v1/people/birthdays", tags=["people"])
def upcoming_birthdays(days: int = Query(30, ge=1, le=365)):
    """Get upcoming birthdays."""
    from psb.tools.people_manager import get_upcoming_birthdays
    return get_upcoming_birthdays(days=days)


# ── Briefing ─────────────────────────────────────────────────────────────────

@app.get("/api/v1/briefing", tags=["briefing"])
def briefing():
    """Generate a daily cross-domain briefing."""
    from psb.tools.briefing import daily_briefing
    return daily_briefing()


# ── Health Check ─────────────────────────────────────────────────────────────

@app.get("/api/v1/status", tags=["system"])
def status():
    """API health check."""
    from psb.tools.memory_tools import _DB_PATH
    return {
        "status": "ok",
        "db_path": str(_DB_PATH),
        "db_exists": _DB_PATH.exists(),
        "version": "0.1.0",
    }


# ── Run directly ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
