---
name: toggl
description: >
  Track time with Toggl. Start and stop timers, check what's currently running,
  list recent time entries, and get a daily summary of hours worked.
  Use when the user says things like "start a timer for X", "stop the timer",
  "what am I tracking?", "show me today's time", or "how long did I work today?".
metadata: {"openclaw": {"requires": {"env": ["TOGGL_API_KEY"]}, "emoji": "⏱", "primaryEnv": "TOGGL_API_KEY", "user-invocable": true}}
---

## Toggl Time Tracking Skill

This skill connects to the Toggl Track REST API v9 to manage time entries.

### When to invoke
- User wants to start tracking time on a task → call `start_timer(description)`
- User wants to stop the current timer → call `stop_timer()`
- User asks what they are currently tracking → call `get_current_timer()`
- User wants recent entries or a log → call `list_recent_entries(days=N)`
- User asks for today's/a specific day's summary → call `get_daily_summary(date)`

### Available functions (in `toggl_skill.py`)

| Function | Args | Returns |
|---|---|---|
| `get_profile()` | — | User profile dict |
| `get_workspace_id()` | — | Default workspace int ID |
| `start_timer(description, project_id, tags)` | description (required) | New time entry dict |
| `stop_timer()` | — | Stopped entry or `{"status":"no_running_timer"}` |
| `get_current_timer()` | — | Running entry or `None` |
| `list_recent_entries(days)` | days (default 7) | List of entry dicts |
| `get_daily_summary(date)` | date "YYYY-MM-DD" (default today) | `{description: seconds, "_total_seconds": N}` |
| `format_duration(seconds)` | seconds int | `"Xh Ym Zs"` string |

### Example interactions

```
User: "Start a timer for writing docs"
→ start_timer("writing docs")
→ Reply: "Started timer for 'writing docs' ⏱"

User: "Stop the timer"
→ stop_timer()
→ Reply: "Stopped. You worked on 'writing docs' for 23m 15s."

User: "What am I tracking right now?"
→ get_current_timer()
→ Reply: "Currently tracking: 'writing docs' (started 14 min ago)"

User: "How much time did I log today?"
→ get_daily_summary()
→ Reply: "Today: writing docs 1h 20m, code review 45m. Total: 2h 5m."
```

### Error handling
- If `TOGGL_API_KEY` is missing, raise a clear message asking the user to set it.
- If no timer is running and stop is called, return the `no_running_timer` status gracefully.
