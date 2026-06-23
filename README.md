# PSB — Personal Second Brain

> A local-first personal data substrate for health, tasks, goals, lists, events, and people — powered by SQLite, Python, CLI, and REST API.

<!-- Badges -->
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![SQLite](https://img.shields.io/badge/storage-SQLite-lightgrey)

---

## What is PSB?

PSB is a **personal data substrate** — a single, portable database and toolkit that captures everything about your life in one place. Health metrics, tasks, goals, projects, lists, calendar events, people, and daily briefings all live in a local SQLite file you own completely.

- **Local-first**: Your data never leaves your machine unless you want it to.
- **Single file**: One `.db` file holds everything. Back it up, sync it, move it.
- **Three interfaces**: Python library, CLI, and REST API — use whichever fits.
- **Agent-ready**: Any LLM (OpenAI, Claude, local models) can call the REST API as a tool.

---

## Quick Start

```bash
# Install
pip install psb

# Initialize your database
psb init

# Log some data
psb log health --weight 175 --sleep 7.5 --mood 8
psb add task "Ship PSB v1.0" --project psb --priority high
psb add event "Dentist" --date 2026-07-01 --time 10:00

# Get your daily briefing
psb briefing
```

---

## Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   CLI (Typer) │     │  REST API    │     │ Python Import│
│   psb <cmd>   │     │  FastAPI     │     │ from psb ... │
└──────┬───────┘     └──────┬───────┘     └──────┬───────┘
       │                    │                    │
       └────────────┬───────┘────────────────────┘
                    ▼
          ┌──────────────────┐
          │   PSB Core       │
          │   Python Tools   │
          └────────┬─────────┘
                   ▼
          ┌──────────────────┐
          │   SQLite (.db)   │
          └──────────────────┘
```

- **SQLite** — single-file storage, zero config, portable
- **Python tools** — core functions for every domain (health, tasks, events, etc.)
- **CLI** — Typer-based command-line interface
- **REST API** — FastAPI server, JSON in/out, agent-friendly

---

## Domains

- **Health** — Log weight, sleep, mood, energy, notes. Track trends over time.
- **Tasks / Goals / Projects** — Hierarchical items with status, priority, due dates, tags, and dependencies.
- **Lists** — Named collections (groceries, reading list, gift ideas) with ordered items.
- **Events** — Calendar entries with date, time, location, and recurrence.
- **People** — Contact-like records with relationship context, birthdays, and notes.
- **Food & Exercise** — Detailed nutrition and workout logging tied to daily health records.
- **Medications** — Track prescriptions, dosages, and schedules.
- **Briefing** — AI-generated daily summary pulling from all domains.

---

## CLI Usage

```bash
# Health
psb log health --weight 175 --sleep 7.5 --mood 8 --energy 7
psb query health --last 7d

# Tasks
psb add task "Write README" --project psb --priority high --due 2026-06-25
psb query tasks --status open --project psb
psb complete task 42

# Lists
psb add list "Groceries"
psb add list-item "Groceries" "Oat milk"
psb show list "Groceries"

# Events
psb add event "Team standup" --date 2026-06-24 --time 09:00 --recur weekly
psb query events --next 7d

# People
psb add person "Alice" --relationship friend --birthday 1990-03-15
psb query people --search alice

# Briefing
psb briefing              # Today's summary
psb briefing --date 2026-06-25
```

---

## API Usage

Start the server:

```bash
psb serve                  # http://localhost:8000
# or
uvicorn psb.api:app --host 0.0.0.0 --port 8000
```

Example requests:

```bash
# Log health
curl -X POST http://localhost:8000/health \
  -H "Content-Type: application/json" \
  -d '{"weight": 175, "sleep_hours": 7.5, "mood": 8}'

# Create a task
curl -X POST http://localhost:8000/items \
  -H "Content-Type: application/json" \
  -d '{"title": "Ship v1.0", "type": "task", "priority": "high"}'

# Query tasks
curl "http://localhost:8000/items?type=task&status=open"

# Get briefing
curl "http://localhost:8000/briefing"

# Add event
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -d '{"title": "Dentist", "date": "2026-07-01", "time": "10:00"}'
```

---

## Python Usage

```python
from psb.health import log_health, query_health
from psb.items import add_item, query_items, complete_item
from psb.events import add_event, query_events
from psb.briefing import generate_briefing

# Log health
log_health(weight=175, sleep_hours=7.5, mood=8)

# Query last 7 days
records = query_health(last_days=7)

# Add and complete a task
item_id = add_item("Ship v1.0", item_type="task", priority="high")
complete_item(item_id)

# Query open tasks
tasks = query_items(item_type="task", status="open")

# Daily briefing
briefing = generate_briefing()
print(briefing)
```

---

## Configuration

PSB uses environment variables with sensible defaults:

| Variable | Default | Description |
|---|---|---|
| `PSB_DB_PATH` | `~/.psb/psb.db` | Path to SQLite database |
| `PSB_CONFIG` | `~/.psb/config.json` | Config file path |
| `PSB_API_HOST` | `0.0.0.0` | API server host |
| `PSB_API_PORT` | `8000` | API server port |
| `PSB_LOG_LEVEL` | `INFO` | Logging level |

Or use `~/.psb/config.json`:

```json
{
  "db_path": "~/.psb/psb.db",
  "api": { "host": "0.0.0.0", "port": 8000 },
  "briefing": { "timezone": "America/Los_Angeles" }
}
```

---

## Docker

```bash
# Build and run
docker build -t psb .
docker run -p 8000:8000 -v psb-data:/data psb

# Or with docker-compose
docker compose up -d
```

Your database persists in the `psb-data` volume at `/data/psb.db`.

---

## Agent Integration

PSB is designed to be called by AI agents as a tool backend. Any LLM that can make HTTP requests can use PSB:

- **OpenAI function calling** — point tool definitions at PSB's REST endpoints
- **Claude tool use** — define PSB endpoints as tools in your system prompt
- **Local models** — any agent framework (LangChain, AutoGen, etc.) can call the API

The `/briefing` endpoint is especially useful as context injection for daily AI assistants.

```python
# Example: give an LLM your daily context
import requests
briefing = requests.get("http://localhost:8000/briefing").json()
system_prompt = f"User context:\n{briefing['summary']}"
```

---

## Contributing

Contributions welcome! This project is in active early development.

1. Fork the repo
2. Create a feature branch (`git checkout -b feat/my-feature`)
3. Commit your changes
4. Open a Pull Request

Please open an issue first for major changes.

---

## License

MIT — see [LICENSE](LICENSE) for details.
