import sys, os, warnings
warnings.filterwarnings("ignore")
from pathlib import Path
from datetime import datetime, timezone


def load_env():
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, val = line.partition("=")
                os.environ.setdefault(key.strip(), val.strip())


load_env()

ROOT = str(Path(__file__).parent)
for skill in ["toggl-skill", "email-skill", "slack-skill", "openrouter-skill"]:
    sys.path.insert(0, os.path.join(ROOT, skill))

from toggl_skill import get_daily_summary, format_duration, list_recent_entries
from email_skill import fetch_unread
from slack_skill import send_to_default
from openrouter_skill import chat_with_system


def build_digest():
    today = datetime.now(timezone.utc).strftime("%A, %d %B %Y")
    sections = []

    print("Fetching Toggl summary...")
    try:
        summary = get_daily_summary()
        total = summary.pop("_total_seconds", 0)
        if summary:
            toggl_text = "Time logged today:\n"
            for desc, secs in summary.items():
                toggl_text += f"  {desc}: {format_duration(secs)}\n"
            toggl_text += f"  Total: {format_duration(total)}"
        else:
            entries = list_recent_entries(days=2)
            toggl_text = f"No time logged yet today. Yesterday: {format_duration(sum(e.get('duration',0) for e in entries if e.get('duration',0)>0))}"
        sections.append(("Time Tracking", toggl_text))
    except Exception as e:
        sections.append(("Time Tracking", f"Could not fetch Toggl data: {e}"))

    print("Fetching unread emails...")
    try:
        emails = fetch_unread(limit=10)
        if emails:
            email_text = f"{len(emails)} unread email(s):\n"
            for e in emails[:5]:
                email_text += f"  From: {e['from'][:50]}\n  Subject: {e['subject']}\n"
            if len(emails) > 5:
                email_text += f"  ... and {len(emails)-5} more."
        else:
            email_text = "Inbox is clean - no unread emails."
        sections.append(("Email", email_text))
    except Exception as e:
        sections.append(("Email", f"Could not fetch emails: {e}"))

    print("Generating AI digest...")
    raw_digest = "\n\n".join(f"=== {title} ===\n{content}" for title, content in sections)

    ai_summary = chat_with_system(
        "You are OpenClaw, a personal productivity assistant. Write a friendly, motivating evening briefing based on the data below. Use bullet points. Keep it under 200 words. End with one actionable suggestion.",
        f"Date: {today}\n\n{raw_digest}",
    )

    divider = "-" * 40
    final = f"OpenClaw Evening Digest - {today}\n{divider}\n{ai_summary}\n{divider}\n"
    for title, content in sections:
        final += f"\n{title}:\n{content}\n"

    return final


if __name__ == "__main__":
    print("=== OpenClaw Daily Digest ===\n")
    digest = build_digest()

    print("\n" + "=" * 50)
    print(digest)
    print("=" * 50)

    print("\nPosting to Slack...")
    try:
        result = send_to_default(digest)
        print(f"Posted to {result['channel']}")
    except Exception as e:
        print(f"Slack post failed: {e}")
