import os
import requests
from requests.auth import HTTPBasicAuth
from datetime import datetime, timedelta, timezone

TOGGL_API_KEY = os.getenv("TOGGL_API_KEY")
BASE_URL = "https://api.track.toggl.com/api/v9"


def _auth():
    return HTTPBasicAuth(TOGGL_API_KEY, "api_token")


def _headers():
    return {"Content-Type": "application/json"}


def get_profile():
    resp = requests.get(f"{BASE_URL}/me", auth=_auth(), headers=_headers())
    resp.raise_for_status()
    return resp.json()


def get_workspace_id():
    return get_profile().get("default_workspace_id")


def list_projects():
    wid = get_workspace_id()
    resp = requests.get(
        f"{BASE_URL}/workspaces/{wid}/projects",
        auth=_auth(),
        headers=_headers(),
    )
    resp.raise_for_status()
    return [
        {"id": p["id"], "name": p["name"], "color": p.get("color", "")}
        for p in resp.json()
        if p.get("active", True)
    ]


def get_project_id_by_name(name):
    name_lower = name.lower()
    for p in list_projects():
        if name_lower in p["name"].lower():
            return p["id"]
    return None


def start_timer(description, project_id=None, project_name=None, tags=None):
    wid = get_workspace_id()
    if not project_id and project_name:
        project_id = get_project_id_by_name(project_name)
    payload = {
        "description": description,
        "start": datetime.now(timezone.utc).isoformat(),
        "workspace_id": wid,
        "created_with": "OpenClaw",
        "duration": -1,
    }
    if project_id:
        payload["project_id"] = project_id
    if tags:
        payload["tags"] = tags
    resp = requests.post(
        f"{BASE_URL}/workspaces/{wid}/time_entries",
        json=payload,
        auth=_auth(),
        headers=_headers(),
    )
    resp.raise_for_status()
    return resp.json()


def stop_timer():
    wid = get_workspace_id()
    current = get_current_timer()
    if not current:
        return {"status": "no_running_timer"}
    entry_id = current["id"]
    resp = requests.patch(
        f"{BASE_URL}/workspaces/{wid}/time_entries/{entry_id}/stop",
        auth=_auth(),
        headers=_headers(),
    )
    resp.raise_for_status()
    return resp.json()


def get_current_timer():
    resp = requests.get(
        f"{BASE_URL}/me/time_entries/current",
        auth=_auth(),
        headers=_headers(),
    )
    resp.raise_for_status()
    return resp.json()


def list_recent_entries(days=7):
    now = datetime.now(timezone.utc)
    start = (now - timedelta(days=days)).date().isoformat()
    # end_date is exclusive in Toggl API, so use tomorrow to include today's entries
    end = (now + timedelta(days=1)).date().isoformat()
    resp = requests.get(
        f"{BASE_URL}/me/time_entries",
        params={"start_date": start, "end_date": end},
        auth=_auth(),
        headers=_headers(),
    )
    resp.raise_for_status()
    return resp.json()


def format_duration(seconds):
    if seconds < 0:
        seconds = 0
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    if h:
        return f"{h}h {m}m {s}s"
    if m:
        return f"{m}m {s}s"
    return f"{s}s"


def get_daily_summary():
    # Use local date so users in non-UTC timezones get correct "today" results
    local_now = datetime.now().astimezone()
    local_today_str = local_now.date().isoformat()
    entries = list_recent_entries(days=1)
    summary = {}
    total = 0
    for e in entries:
        dur = e.get("duration", 0)
        if dur < 0:
            continue
        # Filter to only entries that started on today's local date
        start_str = e.get("start", "")
        if start_str:
            entry_local_date = datetime.fromisoformat(start_str.replace("Z", "+00:00")).astimezone().date().isoformat()
            if entry_local_date != local_today_str:
                continue
        desc = e.get("description") or "(no description)"
        summary[desc] = summary.get(desc, 0) + dur
        total += dur
    summary["_total_seconds"] = total
    return summary
