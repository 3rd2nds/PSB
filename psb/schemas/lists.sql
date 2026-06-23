-- lists.sql
-- Stores named lists for the assets agent.
-- A list is a container — its items live in list_items.sql.
--
-- Examples of lists:
--   name="Grocery", category="grocery", list_type="shopping"
--   name="Music Gear Wishlist", category="music", list_type="wish"
--   name="Car Maintenance", category="automotive", list_type="checklist"
--
-- Status values: active, archived

CREATE TABLE IF NOT EXISTS lists (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    -- Human-readable name shown to the user
    name        TEXT    NOT NULL,
    -- Domain bucket: grocery, automotive, music, household, clothing, tech, etc.
    category    TEXT    NOT NULL,
    -- shopping | wish | reference | checklist
    list_type   TEXT    DEFAULT 'shopping',
    -- active | archived
    status      TEXT    DEFAULT 'active',
    -- ISO 8601 timestamps
    created_at  TEXT,
    updated_at  TEXT
);
