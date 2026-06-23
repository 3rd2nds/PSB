-- item_dependencies.sql
-- "Item A cannot be completed until item B is done."
-- Replaces goal_dependencies.sql — works across all item types.

CREATE TABLE IF NOT EXISTS item_dependencies (
    item_id        INTEGER NOT NULL REFERENCES items(id),
    depends_on_id  INTEGER NOT NULL REFERENCES items(id),
    PRIMARY KEY (item_id, depends_on_id)
);
