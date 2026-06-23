-- health_log.sql — Wide table for all health check-in data.
-- sensitive: true — personal health data.
--
-- One row per check-in. Multiple entries per day supported (intraday tracking).
-- All metric columns are nullable — a check-in only populates what's relevant.
-- NULL means "not recorded in this entry", not "zero" or "missed".
--
-- Medications are tracked as boolean columns (med_1, med_2, etc.). The
-- `medications` reference table holds metadata (name, dosage, frequency).
-- To add a new medication, use ALTER TABLE ADD COLUMN med_N INTEGER CHECK(med_N IN (0,1))
-- and add the corresponding row to the `medications` table. Update _MED_COLUMNS
-- in tools/med_data.py to match.
--
-- Examples:
--   SELECT date, mood, energy FROM health_log WHERE date = '2026-06-08';
--   SELECT AVG(mood) FROM health_log WHERE mood IS NOT NULL AND date >= '2026-06-01';
--   SELECT * FROM health_log WHERE substance_use = 1 AND date >= date('now', '-7 days');

CREATE TABLE IF NOT EXISTS health_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    -- ISO date: "2026-06-08"
    date            TEXT    NOT NULL,
    -- Time of entry: "10:42" — when this was logged
    time            TEXT,
    -- Mood rating (1 = terrible, 10 = great)
    mood            INTEGER CHECK(mood BETWEEN 1 AND 10),
    -- Energy rating (1 = exhausted, 10 = wired)
    energy          INTEGER CHECK(energy BETWEEN 1 AND 10),
    -- Sleep duration in decimal hours
    sleep_hours     REAL    CHECK(sleep_hours BETWEEN 0 AND 24),
    -- Medication slot 1: 1 = taken, 0 = skipped, NULL = not recorded
    -- Map this column to a row in the `medications` table.
    -- Rename or add more med columns as needed via ALTER TABLE.
    med_1           INTEGER CHECK(med_1 IN (0, 1)),
    -- Medication slot 2: 1 = taken, 0 = skipped, NULL = not recorded
    -- Map this column to a row in the `medications` table.
    med_2           INTEGER CHECK(med_2 IN (0, 1)),
    -- Substance use: 1 = used, 0 = intentionally didn't use, NULL = not recorded
    -- Tracks any substance the user wants to monitor (cannabis, alcohol, etc.)
    substance_use   INTEGER CHECK(substance_use IN (0, 1)),
    -- Freeform context notes
    notes           TEXT,
    -- ISO 8601 timestamp when this record was created
    created_at      TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_health_log_date ON health_log(date);
