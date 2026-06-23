-- items.sql
-- Part of Personal Second Brain (PSB).
-- Unified hierarchy: Goal → Project → Task
-- All three levels live in one table. Type + parent_id determine the level.
-- Tags stored as JSON array string.

CREATE TABLE IF NOT EXISTS items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    description     TEXT,

    -- 'goal' | 'project' | 'task'
    type            TEXT    NOT NULL DEFAULT 'task',

    -- Self-referential: NULL = top-level. A project's parent is a goal.
    -- A task's parent is a project (or a goal directly, or NULL for orphans).
    parent_id       INTEGER REFERENCES items(id),

    -- Life domain (e.g. "health", "career", "music", "home")
    -- Meaningful at every level but especially goals.
    category        TEXT,

    -- active | paused | completed | abandoned | pending | cancelled
    -- Goals/projects typically use: active, paused, completed, abandoned
    -- Tasks typically use: pending, completed, cancelled
    status          TEXT    DEFAULT 'active',

    -- 1=critical, 2=high, 3=normal, 4=low, 5=someday
    priority        INTEGER DEFAULT 3,

    -- low | medium | high — how much mental energy this requires
    mental_effort   TEXT    DEFAULT 'medium',

    -- Task recurrence (only meaningful for type='task')
    is_recurring    INTEGER DEFAULT 0,
    recurrence_days INTEGER,

    -- Scheduling: one-off tasks may have a due_date.
    -- Recurring tasks do NOT — Apple Reminders owns their schedule.
    due_date        TEXT,
    target_date     TEXT,       -- soft deadline / goal horizon

    -- Completion tracking
    last_completed  TEXT,       -- ISO timestamp of most recent completion
    completed_at    TEXT,       -- when a one-time item was finished

    -- Estimates (nullable — unknown values are fine)
    estimated_hours REAL,
    estimated_cost  REAL,

    notes           TEXT,

    -- Timestamps
    created_at      TEXT    NOT NULL,
    updated_at      TEXT
);

CREATE INDEX IF NOT EXISTS idx_items_type ON items(type);
CREATE INDEX IF NOT EXISTS idx_items_parent ON items(parent_id);
CREATE INDEX IF NOT EXISTS idx_items_status ON items(status);
CREATE INDEX IF NOT EXISTS idx_items_category ON items(category);
CREATE INDEX IF NOT EXISTS idx_items_due_date ON items(due_date);
CREATE INDEX IF NOT EXISTS idx_items_mental_effort ON items(mental_effort);
