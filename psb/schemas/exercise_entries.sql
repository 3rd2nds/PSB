-- exercise_entries.sql
-- One row per exercise activity, ever.
-- Append a single entry any time — no check-in session required.
--
-- tags is a JSON array string: '["cardio", "outdoor"]'
-- sensitive: true — personal health data

CREATE TABLE IF NOT EXISTS exercise_entries (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    -- ISO date: "2026-04-13"
    date             TEXT    NOT NULL,
    -- Time of exercise: "14:30" — null if unknown
    time             TEXT,
    -- What was done: "30 min run", "upper body at gym"
    description      TEXT    NOT NULL,
    -- How long in minutes — null if unknown
    duration_minutes INTEGER,
    -- JSON array: '["cardio", "outdoor"]'
    tags             TEXT,
    -- ISO 8601 timestamp when this row was created
    created_at       TEXT    NOT NULL
);
