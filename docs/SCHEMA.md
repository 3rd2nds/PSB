# PSB Schema Reference

All data lives in a single SQLite database. Below is every table, its columns, and example queries.

---

## `health_log`

Daily health metrics — one row per day.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `date` | TEXT NOT NULL | ISO date (YYYY-MM-DD), unique |
| `weight` | REAL | Weight in preferred unit |
| `sleep_hours` | REAL | Hours of sleep |
| `mood` | INTEGER | Mood rating 1–10 |
| `energy` | INTEGER | Energy rating 1–10 |
| `notes` | TEXT | Free-text notes |
| `created_at` | TEXT | ISO timestamp |
| `updated_at` | TEXT | ISO timestamp |

```sql
-- Last 7 days of health data
SELECT * FROM health_log WHERE date >= date('now', '-7 days') ORDER BY date DESC;

-- Average mood this month
SELECT AVG(mood) FROM health_log WHERE date >= date('now', 'start of month');

-- Days with less than 6 hours sleep
SELECT date, sleep_hours FROM health_log WHERE sleep_hours < 6 ORDER BY date DESC;
```

---

## `items`

Tasks, goals, and projects — the core productivity table.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `title` | TEXT NOT NULL | Item title |
| `type` | TEXT NOT NULL | `task`, `goal`, or `project` |
| `status` | TEXT DEFAULT 'open' | `open`, `in_progress`, `done`, `archived` |
| `priority` | TEXT | `low`, `medium`, `high`, `urgent` |
| `project` | TEXT | Parent project name |
| `due_date` | TEXT | ISO date |
| `description` | TEXT | Longer description or notes |
| `parent_id` | INTEGER | FK to `items.id` for hierarchy |
| `created_at` | TEXT | ISO timestamp |
| `updated_at` | TEXT | ISO timestamp |

```sql
-- All open high-priority tasks
SELECT * FROM items WHERE type = 'task' AND status = 'open' AND priority = 'high';

-- Tasks due this week
SELECT * FROM items WHERE type = 'task' AND due_date BETWEEN date('now') AND date('now', '+7 days');

-- All items under a project
SELECT * FROM items WHERE project = 'psb' ORDER BY priority, due_date;
```

---

## `item_completions`

Completion history for items — tracks when items were completed.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `item_id` | INTEGER NOT NULL | FK to `items.id` |
| `completed_at` | TEXT NOT NULL | ISO timestamp |
| `notes` | TEXT | Optional completion notes |

```sql
-- Items completed today
SELECT i.title, ic.completed_at FROM item_completions ic
JOIN items i ON i.id = ic.item_id WHERE ic.completed_at >= date('now');

-- Completion count by week
SELECT strftime('%Y-W%W', completed_at) AS week, COUNT(*) FROM item_completions GROUP BY week;
```

---

## `item_tags`

Tags attached to items — many-to-many relationship.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `item_id` | INTEGER NOT NULL | FK to `items.id` |
| `tag` | TEXT NOT NULL | Tag string |

```sql
-- All tags for an item
SELECT tag FROM item_tags WHERE item_id = 42;

-- All items with a specific tag
SELECT i.* FROM items i JOIN item_tags t ON i.id = t.item_id WHERE t.tag = 'urgent';
```

---

## `item_dependencies`

Dependency edges between items — item A blocks item B.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `item_id` | INTEGER NOT NULL | FK to `items.id` (the blocked item) |
| `depends_on_id` | INTEGER NOT NULL | FK to `items.id` (the blocking item) |

```sql
-- What blocks item 42?
SELECT i.* FROM items i JOIN item_dependencies d ON i.id = d.depends_on_id WHERE d.item_id = 42;

-- Unblocked open tasks (no incomplete dependencies)
SELECT i.* FROM items i WHERE i.type = 'task' AND i.status = 'open'
AND NOT EXISTS (
  SELECT 1 FROM item_dependencies d JOIN items dep ON dep.id = d.depends_on_id
  WHERE d.item_id = i.id AND dep.status != 'done'
);
```

---

## `events`

Calendar events with optional recurrence.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `title` | TEXT NOT NULL | Event title |
| `date` | TEXT NOT NULL | ISO date |
| `time` | TEXT | Time (HH:MM) |
| `end_time` | TEXT | End time (HH:MM) |
| `location` | TEXT | Location string |
| `description` | TEXT | Notes |
| `recurrence` | TEXT | `daily`, `weekly`, `monthly`, `yearly`, or NULL |
| `created_at` | TEXT | ISO timestamp |

```sql
-- Events in the next 7 days
SELECT * FROM events WHERE date BETWEEN date('now') AND date('now', '+7 days') ORDER BY date, time;

-- All recurring events
SELECT * FROM events WHERE recurrence IS NOT NULL;
```

---

## `lists`

Named collections (groceries, reading list, etc.).

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `name` | TEXT NOT NULL UNIQUE | List name |
| `description` | TEXT | Optional description |
| `created_at` | TEXT | ISO timestamp |

```sql
-- All lists
SELECT name, description FROM lists ORDER BY name;
```

---

## `list_items`

Items within a list, ordered.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `list_id` | INTEGER NOT NULL | FK to `lists.id` |
| `content` | TEXT NOT NULL | Item text |
| `checked` | INTEGER DEFAULT 0 | 0 = unchecked, 1 = checked |
| `position` | INTEGER | Sort order |
| `created_at` | TEXT | ISO timestamp |

```sql
-- All unchecked items in a list
SELECT li.content FROM list_items li JOIN lists l ON l.id = li.list_id
WHERE l.name = 'Groceries' AND li.checked = 0 ORDER BY li.position;

-- Check off an item
UPDATE list_items SET checked = 1 WHERE id = 7;
```

---

## `food_entries`

Nutrition logging tied to a date.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `date` | TEXT NOT NULL | ISO date |
| `meal` | TEXT | `breakfast`, `lunch`, `dinner`, `snack` |
| `description` | TEXT | What was eaten |
| `calories` | INTEGER | Estimated calories |
| `protein_g` | REAL | Protein in grams |
| `carbs_g` | REAL | Carbs in grams |
| `fat_g` | REAL | Fat in grams |
| `created_at` | TEXT | ISO timestamp |

```sql
-- Today's total calories
SELECT SUM(calories) FROM food_entries WHERE date = date('now');

-- Protein intake last 7 days
SELECT date, SUM(protein_g) AS total_protein FROM food_entries
WHERE date >= date('now', '-7 days') GROUP BY date ORDER BY date;
```

---

## `exercise_entries`

Workout and activity logging.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `date` | TEXT NOT NULL | ISO date |
| `type` | TEXT | Exercise type (run, lift, yoga, etc.) |
| `duration_min` | INTEGER | Duration in minutes |
| `distance_km` | REAL | Distance if applicable |
| `calories_burned` | INTEGER | Estimated calories burned |
| `notes` | TEXT | Workout notes |
| `created_at` | TEXT | ISO timestamp |

```sql
-- This week's workouts
SELECT * FROM exercise_entries WHERE date >= date('now', '-7 days') ORDER BY date;

-- Total running distance this month
SELECT SUM(distance_km) FROM exercise_entries
WHERE type = 'run' AND date >= date('now', 'start of month');
```

---

## `medications`

Prescription and supplement tracking.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `name` | TEXT NOT NULL | Medication name |
| `dosage` | TEXT | Dosage string (e.g., "10mg") |
| `frequency` | TEXT | How often (e.g., "daily", "2x daily") |
| `start_date` | TEXT | When started |
| `end_date` | TEXT | When stopped (NULL if ongoing) |
| `notes` | TEXT | Notes |
| `created_at` | TEXT | ISO timestamp |

```sql
-- Current medications
SELECT name, dosage, frequency FROM medications WHERE end_date IS NULL;

-- Medication history
SELECT * FROM medications ORDER BY start_date DESC;
```

---

## `people`

Contacts and relationship context.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `name` | TEXT NOT NULL | Full name |
| `relationship` | TEXT | friend, family, colleague, etc. |
| `email` | TEXT | Email address |
| `phone` | TEXT | Phone number |
| `birthday` | TEXT | ISO date |
| `notes` | TEXT | Context, preferences, etc. |
| `last_contact` | TEXT | Date of last interaction |
| `created_at` | TEXT | ISO timestamp |

```sql
-- Upcoming birthdays (next 30 days)
SELECT name, birthday FROM people
WHERE strftime('%m-%d', birthday) BETWEEN strftime('%m-%d', 'now') AND strftime('%m-%d', 'now', '+30 days');

-- People you haven't contacted in 30+ days
SELECT name, last_contact FROM people
WHERE last_contact < date('now', '-30 days') ORDER BY last_contact;
```

---

## `agent_memories`

Key-value store for AI agent context and memory.

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Auto-increment ID |
| `key` | TEXT NOT NULL | Memory key (unique) |
| `value` | TEXT NOT NULL | Memory value (often JSON) |
| `category` | TEXT | Optional grouping |
| `created_at` | TEXT | ISO timestamp |
| `updated_at` | TEXT | ISO timestamp |

```sql
-- Get a specific memory
SELECT value FROM agent_memories WHERE key = 'user_preferences';

-- All memories in a category
SELECT key, value FROM agent_memories WHERE category = 'context';

-- Upsert a memory
INSERT INTO agent_memories (key, value, category, created_at, updated_at)
VALUES ('last_briefing', '{}', 'system', datetime('now'), datetime('now'))
ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = datetime('now');
```
