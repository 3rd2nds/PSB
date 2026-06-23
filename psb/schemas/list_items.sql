-- list_items.sql
-- Individual items inside a list (see lists.sql for the list containers).
--
-- Status values: pending, purchased, removed
-- Priority scale: 1=urgent, 5=whenever
-- Tags are stored as a JSON array string, e.g. '["urgent", "bulk"]'

CREATE TABLE IF NOT EXISTS list_items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    -- Which list this item belongs to
    list_id         INTEGER REFERENCES lists(id),
    -- The item itself — what to buy, do, or reference
    content         TEXT    NOT NULL,
    -- Optional quantity, free text: "2 lbs", "x3", "1 pack"
    quantity        TEXT,
    -- pending | purchased | removed
    status          TEXT    DEFAULT 'pending',
    -- 1=urgent, 2=soon, 3=normal, 4=low, 5=whenever
    priority        INTEGER DEFAULT 3,
    -- ISO 8601 timestamp when item was added
    added_at        TEXT,
    -- ISO 8601 timestamp when marked purchased/completed (null if still pending)
    completed_at    TEXT,
    notes           TEXT,
    -- JSON array as text: '["fragile", "cold-chain"]'
    tags            TEXT,
    -- Estimated purchase price in dollars — null until known
    estimated_price REAL,
    -- Where to buy this item: "Home Depot", "RockAuto" — null until known
    store           TEXT
);
