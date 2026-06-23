-- item_tags.sql
-- Many-to-many relationship between items and tags
-- Replaces task_tags.sql — works for goals, projects, and tasks alike.

CREATE TABLE IF NOT EXISTS item_tags (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL,
    tag     TEXT    NOT NULL,

    FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE,
    UNIQUE(item_id, tag)
);

CREATE INDEX IF NOT EXISTS idx_item_tags_item ON item_tags(item_id);
CREATE INDEX IF NOT EXISTS idx_item_tags_tag ON item_tags(tag);
