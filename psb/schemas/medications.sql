-- medications.sql — Define medications and their schedules.
-- Part of Personal Second Brain (PSB).
--
-- Each row is one medication you track. Frequency and reminder settings
-- live here; actual "I took it" logs go in the health_log table as
-- boolean med columns (med_1, med_2, etc.).
--
-- The med_N columns in health_log map to rows here by convention:
--   med_1 → medications row with id=1
--   med_2 → medications row with id=2
--   ...and so on.
-- When you add a new medication, INSERT a row here AND ALTER TABLE health_log
-- to add the corresponding med_N column.

CREATE TABLE IF NOT EXISTS medications (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,              -- e.g. "Adderall", "Vitamin D"
    dosage          TEXT,                       -- e.g. "20mg", "1000 IU"
    frequency       TEXT,                       -- e.g. "daily", "twice daily", "as needed"
    time_of_day     TEXT,                       -- e.g. "morning", "evening", "morning,evening"
    notes           TEXT,                       -- e.g. "take with food"
    active          INTEGER DEFAULT 1,          -- 1 = currently taking, 0 = discontinued
    created_at      TEXT NOT NULL,
    updated_at      TEXT
);

CREATE INDEX IF NOT EXISTS idx_medications_active ON medications(active);
