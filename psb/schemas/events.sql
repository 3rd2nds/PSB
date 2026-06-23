-- events.sql
-- Part of Personal Second Brain (PSB).
-- Calendar events for the social/events agent.
-- sensitive: true — contains location data and people's names.
--
-- Supports both local events and events synced from external calendars (e.g. Google).
-- recurring is a JSON object describing recurrence: '{"frequency": "weekly", "day": "monday"}'
-- people is a JSON array of names: '["Alex", "Mom"]'
-- external_source values: "google_calendar", null (for local-only events)

CREATE TABLE IF NOT EXISTS events (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT    NOT NULL,
    description     TEXT,
    -- ISO date: "2025-07-04"
    date            TEXT    NOT NULL,
    -- Optional time string: "14:30"
    time            TEXT,
    -- Optional end time: "16:00"
    end_time        TEXT,
    -- JSON object for recurring events, null for one-time events
    recurring       TEXT,
    -- Domain/type: "birthday", "appointment", "social", "work", etc.
    category        TEXT,
    -- Where the event takes place (sensitive: location data)
    location        TEXT,
    -- JSON array of attendees/people involved: '["Alex", "Sam"]'
    people          TEXT,
    -- ID from the external calendar (for deduplication on sync)
    external_id     TEXT,
    -- Which service it came from: "google_calendar", null for local
    external_source TEXT,
    -- ISO 8601 timestamps
    created_at      TEXT,
    updated_at      TEXT
);
