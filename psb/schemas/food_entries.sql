-- food_entries.sql
-- One row per food item consumed, ever.
-- Not tied to a check-in session — append a single entry any time.
--
-- type values: meal | meal-filler | snack | sweet | fasting | null
-- tags is a JSON array string: '["junk food", "late night"]'
-- drink: 1 if this entry is a beverage, 0 if it is food (INTEGER used for boolean — SQLite has no native bool type)
-- sensitive: true — personal health data

CREATE TABLE IF NOT EXISTS food_entries (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    -- ISO date: "2026-04-13"
    date        TEXT    NOT NULL,
    -- Time of consumption: "22:30" — null if unknown
    time        TEXT,
    -- What was eaten: "pint of Ben & Jerry's Half Baked"
    description TEXT    NOT NULL,
    -- Freeform quantity: "1 pint", "2 slices" — null ok
    quantity    TEXT,
    -- meal | meal-filler | snack | sweet | fasting | null
    type        TEXT,
    -- JSON array: '["junk food", "late night"]'
    tags        TEXT,
    -- 1 = beverage, 0 = food, null = unspecified
    drink       INTEGER DEFAULT 0,
    -- ISO 8601 timestamp when this row was created (may differ from date)
    created_at  TEXT    NOT NULL
);
