#!/usr/bin/env python3
"""
PSB Agent Integration — wire PSB into any LLM agent.

This example shows two patterns:
  1. OpenAI function-calling tool definitions (works with GPT-4, Claude, etc.)
  2. A simple agent loop that calls the PSB REST API

The PSB API server must be running:
    uvicorn psb.api:app --host 0.0.0.0 --port 8000 --reload

Then run:
    python examples/agent_integration.py
"""

import json
import httpx

# ── Configuration ────────────────────────────────────────────────────────────

PSB_BASE_URL = "http://localhost:8000"


# ═══════════════════════════════════════════════════════════════════════════════
# PART 1: Tool Definitions (OpenAI function-calling format)
#
# These JSON schemas tell an LLM what tools are available.
# Works with OpenAI, Anthropic (via tools), LangChain, or any framework
# that supports function calling.
# ═══════════════════════════════════════════════════════════════════════════════

PSB_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "log_health",
            "description": "Log a health check-in with mood (1-10), energy (1-10), and/or sleep hours. All fields optional — log whatever the user mentions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "mood": {"type": "integer", "minimum": 1, "maximum": 10, "description": "Mood rating 1-10"},
                    "energy": {"type": "integer", "minimum": 1, "maximum": 10, "description": "Energy level 1-10"},
                    "sleep_hours": {"type": "number", "minimum": 0, "maximum": 24, "description": "Hours of sleep"},
                    "notes": {"type": "string", "description": "Optional context or notes"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_item",
            "description": "Create a goal, project, or task. Tasks can be linked to projects, projects to goals.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Item name"},
                    "type": {"type": "string", "enum": ["goal", "project", "task"], "description": "Item type"},
                    "description": {"type": "string", "description": "Details about the item"},
                    "parent_id": {"type": "integer", "description": "Parent item ID (project→goal, task→project)"},
                    "category": {"type": "string", "description": "Category for grouping"},
                    "priority": {"type": "integer", "minimum": 1, "maximum": 5, "description": "1=low, 5=urgent. Default 3."},
                    "mental_effort": {"type": "string", "enum": ["low", "medium", "high"]},
                    "due_date": {"type": "string", "description": "ISO date YYYY-MM-DD"},
                    "tags": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["name", "type"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_items",
            "description": "List goals, projects, or tasks with filters. Returns active items by default.",
            "parameters": {
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": ["goal", "project", "task"]},
                    "status": {"type": "string", "enum": ["active", "completed"]},
                    "category": {"type": "string"},
                    "parent_id": {"type": "integer"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "complete_item",
            "description": "Mark a goal, project, or task as completed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "item_id": {"type": "integer", "description": "ID of the item to complete"},
                    "notes": {"type": "string", "description": "Completion notes"},
                },
                "required": ["item_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_event",
            "description": "Add a calendar event.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "date": {"type": "string", "description": "ISO date YYYY-MM-DD"},
                    "time": {"type": "string", "description": "HH:MM format"},
                    "end_time": {"type": "string", "description": "HH:MM format"},
                    "description": {"type": "string"},
                    "location": {"type": "string"},
                    "people": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["title", "date"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_person",
            "description": "Add a person to contacts.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "email": {"type": "string"},
                    "phone": {"type": "string"},
                    "birthday": {"type": "string", "description": "ISO date YYYY-MM-DD"},
                    "relationship": {"type": "string"},
                    "notes": {"type": "string"},
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_briefing",
            "description": "Get a comprehensive daily briefing covering events, health, tasks, goals, lists, and birthdays. Call this when the user asks for a summary of their day or status.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_health_summary",
            "description": "Get aggregated health metrics (mood, energy, sleep averages) for the last N days.",
            "parameters": {
                "type": "object",
                "properties": {
                    "days": {"type": "integer", "minimum": 1, "maximum": 365, "description": "Lookback period in days (default 7)"},
                },
                "required": [],
            },
        },
    },
]


# ═══════════════════════════════════════════════════════════════════════════════
# PART 2: Tool Execution — call PSB REST API based on tool name + args
# ═══════════════════════════════════════════════════════════════════════════════

def execute_tool(tool_name: str, arguments: dict) -> dict:
    """
    Route a tool call to the correct PSB API endpoint.

    This is the bridge between the LLM's function calls and your PSB instance.
    Each tool maps to one REST endpoint.
    """
    client = httpx.Client(base_url=PSB_BASE_URL, timeout=10)

    try:
        if tool_name == "log_health":
            r = client.post("/api/v1/health/log", json=arguments)

        elif tool_name == "get_health_summary":
            r = client.get("/api/v1/health/summary", params=arguments)

        elif tool_name == "create_item":
            r = client.post("/api/v1/items", json=arguments)

        elif tool_name == "get_items":
            r = client.get("/api/v1/items", params=arguments)

        elif tool_name == "complete_item":
            item_id = arguments.pop("item_id")
            r = client.post(f"/api/v1/items/{item_id}/complete", params=arguments)

        elif tool_name == "create_event":
            r = client.post("/api/v1/events", json=arguments)

        elif tool_name == "add_person":
            r = client.post("/api/v1/people", json=arguments)

        elif tool_name == "get_briefing":
            r = client.get("/api/v1/briefing")

        else:
            return {"error": f"Unknown tool: {tool_name}"}

        r.raise_for_status()
        return r.json()

    except httpx.ConnectError:
        return {"error": "PSB API not running. Start with: uvicorn psb.api:app --port 8000"}
    except httpx.HTTPStatusError as e:
        return {"error": f"API error {e.response.status_code}: {e.response.text}"}
    finally:
        client.close()


# ═══════════════════════════════════════════════════════════════════════════════
# PART 3: Example Agent Loop
#
# A minimal agent that shows how tool calls work end-to-end.
# Replace the simulated LLM responses with real API calls to your LLM.
# ═══════════════════════════════════════════════════════════════════════════════

def demo_agent_loop():
    """
    Simulates an agent conversation to demonstrate the PSB integration pattern.

    In a real agent, you would:
      1. Send PSB_TOOLS as the `tools` parameter to the LLM API
      2. When the LLM returns a tool_call, run execute_tool(name, args)
      3. Send the result back to the LLM for it to formulate a response
      4. Repeat until the LLM responds with text (no more tool calls)
    """
    print("=" * 60)
    print("  PSB Agent Integration Demo")
    print("=" * 60)

    # ── Simulated conversation ───────────────────────────────────────────────

    # User: "How am I doing this week?"
    # Agent decides to call get_briefing + get_health_summary
    print("\n👤 User: How am I doing this week?\n")
    print("🤖 Agent: Let me check your briefing and health data...\n")

    # Tool call 1: daily briefing
    print("  📡 Calling: get_briefing()")
    result = execute_tool("get_briefing", {})
    print(f"  → Result: {json.dumps(result, indent=2, default=str)[:300]}...\n")

    # Tool call 2: health summary
    print("  📡 Calling: get_health_summary(days=7)")
    result = execute_tool("get_health_summary", {"days": 7})
    print(f"  → Result: {json.dumps(result, indent=2, default=str)[:300]}...\n")

    # ── User: "I slept 8 hours, feeling great, energy is high"
    print("👤 User: I slept 8 hours, feeling great, energy is high\n")
    print("🤖 Agent: I'll log that for you.\n")

    print("  📡 Calling: log_health(mood=8, energy=9, sleep_hours=8.0)")
    result = execute_tool("log_health", {"mood": 8, "energy": 9, "sleep_hours": 8.0})
    print(f"  → Result: {json.dumps(result, default=str)}\n")

    # ── User: "Create a task to buy groceries, due tomorrow"
    print("👤 User: Create a task to buy groceries, due tomorrow\n")
    print("🤖 Agent: Creating that task.\n")

    from datetime import date, timedelta
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    print(f"  📡 Calling: create_item(name='Buy groceries', type='task', due_date='{tomorrow}')")
    result = execute_tool("create_item", {
        "name": "Buy groceries",
        "type": "task",
        "due_date": tomorrow,
        "priority": 3,
        "mental_effort": "low",
    })
    print(f"  → Result: {json.dumps(result, default=str)}\n")

    # ── Done ─────────────────────────────────────────────────────────────────
    print("=" * 60)
    print("  Demo complete!")
    print("=" * 60)
    print()
    print("To use PSB with a real LLM agent:")
    print()
    print("  1. Pass PSB_TOOLS as the `tools` parameter:")
    print("       response = openai.chat.completions.create(")
    print("           model='gpt-4',")
    print("           messages=messages,")
    print("           tools=PSB_TOOLS,")
    print("       )")
    print()
    print("  2. When the LLM returns a tool_call, execute it:")
    print("       tool_call = response.choices[0].message.tool_calls[0]")
    print("       result = execute_tool(tool_call.function.name,")
    print("                             json.loads(tool_call.function.arguments))")
    print()
    print("  3. Send the result back and let the LLM respond naturally.")
    print()
    print("  Works with: OpenAI, Anthropic, LangChain, LlamaIndex, etc.")


if __name__ == "__main__":
    demo_agent_loop()
