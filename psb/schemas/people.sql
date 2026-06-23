-- people.sql — Contacts and relationships for PSB.
--
-- Each row represents a person the user wants to track.
-- Birthday format: YYYY-MM-DD (full date enables age calculation and reminders).
-- Use MM-DD if birth year is unknown.
--
-- Examples:
--   SELECT * FROM people WHERE relationship = 'friend';
--   SELECT name, birthday FROM people WHERE birthday IS NOT NULL ORDER BY birthday;

CREATE TABLE IF NOT EXISTS people (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    email           TEXT,
    phone           TEXT,
    -- ISO date: "1990-05-15" or "MM-DD" if year unknown
    birthday        TEXT,
    -- Freeform: "friend", "family", "coworker", "therapist", etc.
    relationship    TEXT,
    notes           TEXT,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_people_name ON people(name);
CREATE INDEX IF NOT EXISTS idx_people_relationship ON people(relationship);
