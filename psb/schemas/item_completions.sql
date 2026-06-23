-- item_completions.sql
-- Track completion history for any item (especially recurring tasks).
-- Replaces task_completions.sql.

CREATE TABLE IF NOT EXISTS item_completions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id     INTEGER NOT NULL,
    completed_at TEXT   NOT NULL,
    notes       TEXT,

    FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_item_completions_item ON item_completions(item_id);
CREATE INDEX IF NOT EXISTS idx_item_completions_date ON item_completions(completed_at);
