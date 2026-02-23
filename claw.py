import sys, os, json, warnings
warnings.filterwarnings("ignore")
from pathlib import Path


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
for skill in ["toggl-skill", "email-skill", "slack-skill", "openrouter-skill", "github-skill"]:
    sys.path.insert(0, os.path.join(ROOT, skill))

SYSTEM_PROMPT = """You are OpenClaw, a personal productivity assistant controlling:
- Toggl time tracking
- Gmail email
- Slack messaging
- OpenRouter AI (Mixtral 8x7B)
- GitHub (via gh CLI)
- Daily digest

Parse the user's message and return a JSON object:
{
  "action": "<one of the actions below>",
  "params": { ...action-specific params... }
}

Available actions:

start_timer              -> { "description": "task name", "project": null }
stop_timer               -> {}
current_timer            -> {}
today_summary            -> {}
recent_entries           -> { "days": 7 }
list_projects            -> {}
check_inbox              -> { "limit": 5 }
summarize_last_email     -> {}
summarize_inbox          -> { "limit": 10 }
summarize_inbox_to_slack -> { "limit": 10 }
search_email             -> { "query": "keyword" }
send_email               -> { "to": "addr", "subject": "sub", "body": "text" }
reply_email              -> { "to": "addr", "subject": "Re: original subject", "body": "reply text" }
post_slack               -> { "message": "text", "channel": null }
send_dm                  -> { "user": "name or user id", "message": "text" }
list_channels            -> {}
list_members             -> {}
summarize_slack          -> { "channel": null, "limit": 10 }
list_prs                 -> { "repo": null, "state": "open" }
list_issues              -> { "repo": null, "state": "open" }
create_issue             -> { "title": "issue title", "body": "", "repo": null }
ci_status                -> { "repo": null }
list_repos               -> {}
run_digest               -> {}
ask_ai                   -> { "prompt": "the question or task", "system": null }
help                     -> {}

Be very flexible with wording. Always return valid JSON only, no extra text.
- "summarize slack / last N slack messages / slack history" -> summarize_slack
- "summarize email / last email" -> summarize_last_email (NOT summarize_slack)"""


def parse_command(user_input):
    from openrouter_skill import chat_with_system
    raw = chat_with_system(SYSTEM_PROMPT, user_input)
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


def handle_start_timer(p):
    from toggl_skill import start_timer
    desc = p.get("description", "Work")
    proj = p.get("project")
    entry = start_timer(desc, project_name=proj) if proj else start_timer(desc)
    proj_note = f" (project: {proj})" if proj else ""
    return f"Timer started for '{entry['description']}'{proj_note} (ID: {entry['id']})"


def handle_stop_timer(p):
    from toggl_skill import stop_timer, format_duration
    result = stop_timer()
    if result.get("status") == "no_running_timer":
        return "No timer is currently running."
    dur = format_duration(result.get("duration", 0))
    return f"Timer stopped. '{result.get('description')}' ran for {dur}"


def handle_current_timer(p):
    from toggl_skill import get_current_timer
    entry = get_current_timer()
    if not entry:
        return "No timer is currently running."
    return f"Currently tracking: '{entry.get('description')}' since {entry.get('start','')[:16].replace('T',' ')} UTC"


def handle_today_summary(p):
    from toggl_skill import get_daily_summary, format_duration
    summary = get_daily_summary()
    total = summary.pop("_total_seconds", 0)
    if not summary:
        return "No time logged today yet."
    lines = ["Today's Time Summary:"]
    for desc, secs in summary.items():
        lines.append(f"  {desc}: {format_duration(secs)}")
    lines.append(f"  Total: {format_duration(total)}")
    return "\n".join(lines)


def handle_recent_entries(p):
    from toggl_skill import list_recent_entries, format_duration
    days = p.get("days", 7)
    entries = list_recent_entries(days=days)
    if not entries:
        return f"No time entries in the last {days} days."
    lines = [f"Last {days} Days:"]
    for e in entries[:15]:
        dur = format_duration(e.get("duration", 0)) if e.get("duration", 0) > 0 else "running"
        lines.append(f"  {e.get('description', '(no desc)')} - {dur}")
    return "\n".join(lines)


def handle_list_projects(p):
    from toggl_skill import list_projects
    projects = list_projects()
    if not projects:
        return "No projects found in your Toggl workspace."
    lines = ["Your Toggl Projects:"]
    for proj in projects:
        lines.append(f"  {proj['name']} (ID: {proj['id']})")
    return "\n".join(lines)


def handle_check_inbox(p):
    from email_skill import fetch_unread
    emails = fetch_unread(limit=p.get("limit", 5))
    if not emails:
        return "Inbox is clean - no unread emails."
    lines = [f"{len(emails)} unread email(s):"]
    for e in emails:
        lines.append(f"  From: {e['from'][:60]}\n  Subject: {e['subject']}\n  Date: {e['date']}")
    return "\n".join(lines)


def handle_summarize_last_email(p):
    from email_skill import fetch_unread
    from openrouter_skill import chat_with_system
    emails = fetch_unread(limit=1)
    if not emails:
        return "No unread emails to summarize."
    e = emails[0]
    summary = chat_with_system(
        "Summarize this email clearly and concisely in 3-5 bullet points.",
        f"From: {e['from']}\nSubject: {e['subject']}\nDate: {e['date']}\n\n{e['body']}",
    )
    return f"Latest email summary\nFrom: {e['from']}\nSubject: {e['subject']}\n\n{summary}"


def handle_summarize_inbox(p):
    from email_skill import fetch_unread
    from openrouter_skill import chat_with_system
    emails = fetch_unread(limit=p.get("limit", 10))
    if not emails:
        return "No unread emails to summarize."
    email_text = "".join(
        f"Email {i}: From {e['from']} | Subject: {e['subject']}\nBody: {e['body'][:400]}\n\n"
        for i, e in enumerate(emails, 1)
    )
    summary = chat_with_system(
        "Summarize these emails in concise bullet points. "
        "For each email, always mention the sender's name or email address at the start of the bullet. "
        "Flag urgent ones. Skip routine automated notifications.",
        f"Unread emails:\n\n{email_text}",
    )
    return f"Inbox Summary ({len(emails)} emails)\n\n{summary}"


def handle_summarize_inbox_to_slack(p):
    result = handle_summarize_inbox(p)
    from slack_skill import send_to_default
    send_to_default(result)
    return result + "\n\nAlso posted to Slack."


def handle_search_email(p):
    from email_skill import search_emails
    query = p.get("query", "")
    if not query:
        return "Please specify a search term."
    emails = search_emails(query, limit=5)
    if not emails:
        return f"No emails found matching '{query}'."
    lines = [f"Emails matching '{query}':"]
    for e in emails:
        lines.append(f"  Subject: {e['subject']}\n  From: {e['from'][:50]}\n  Date: {e['date']}")
    return "\n".join(lines)


def handle_send_email(p):
    from email_skill import send_email
    to, subject, body = p.get("to", ""), p.get("subject", "(no subject)"), p.get("body", "")
    if not to:
        return "I need a recipient address."
    send_email(to, subject, body)
    return f"Email sent to {to} - subject: {subject}"


def handle_reply_email(p):
    from email_skill import fetch_unread_with_ids, reply_email
    from openrouter_skill import chat_with_system
    to = p.get("to")
    body = p.get("body", "")
    subject = p.get("subject", "")
    if not to:
        emails = fetch_unread_with_ids(limit=1)
        if not emails:
            return "No unread emails to reply to."
        last = emails[0]
        to = last.get("from_addr", "")
        subject = subject or last.get("subject", "")
        if not body:
            body = chat_with_system(
                "Draft a short, professional email reply.",
                f"Original email:\nFrom: {last['from']}\nSubject: {last['subject']}\nBody: {last['body'][:500]}\n\nUser's intention: {p.get('body','')}",
            )
    result = reply_email(to, subject, body)
    return f"Reply sent to {to} - {result['subject']}"


def handle_post_slack(p):
    from slack_skill import send_message, send_to_default
    msg = p.get("message", "")
    channel = p.get("channel")
    if not msg:
        return "What should I post to Slack?"
    result = send_message(channel, msg) if channel else send_to_default(msg)
    return f"Posted to {result.get('channel', 'Slack')}: {msg}"


def handle_send_dm(p):
    from slack_skill import send_dm
    user = p.get("user", "")
    msg = p.get("message", "")
    if not user or not msg:
        return "I need a user and a message."
    result = send_dm(user, msg)
    return f"DM sent to {result.get('to_user', user)}: {msg}"


def handle_summarize_slack(p):
    from slack_skill import get_channel_history, list_channels
    from openrouter_skill import chat_with_system
    limit = p.get("limit", 10)

    channels = list_channels()
    if not channels:
        return "No Slack channels found."

    requested = (p.get("channel") or os.getenv("SLACK_DEFAULT_CHANNEL", "")).lstrip("#")
    channel_id = None
    channel_name = None
    for ch in channels:
        if ch["name"] == requested or not requested:
            channel_id = ch["id"]
            channel_name = ch["name"]
            break

    if not channel_id:
        channel_id = channels[0]["id"]
        channel_name = channels[0]["name"]

    messages = get_channel_history(channel_id, limit=limit)
    if not messages:
        return f"No messages found in #{channel_name}."

    msg_text = "\n".join(f"- {m.get('text','')[:200]}" for m in messages if m.get("text"))
    summary = chat_with_system(
        "Summarize these Slack messages concisely. Highlight key decisions, action items, or important info.",
        f"Channel: #{channel_name}\n\nMessages:\n{msg_text}",
    )
    return f"Slack summary ({len(messages)} messages from #{channel_name}):\n\n{summary}"



def handle_list_channels(p):
    from slack_skill import list_channels
    channels = list_channels()
    lines = ["Slack Channels:"]
    for ch in channels:
        lines.append(f"  #{ch['name']} ({ch['num_members']} members)")
    return "\n".join(lines)


def handle_list_members(p):
    from slack_skill import list_members
    members = [m for m in list_members() if not m["is_bot"]]
    lines = [f"Workspace Members ({len(members)}):"]
    for m in members:
        lines.append(f"  {m['real_name']} (@{m['name']}) - ID: {m['id']}")
    return "\n".join(lines)


def handle_list_prs(p):
    from github_skill import list_prs, list_repos
    requested_repo = p.get("repo")
    state = p.get("state", "open")
    try:
        prs = list_prs(repo=requested_repo, state=state)
    except RuntimeError as e:
        if "could not resolve" in str(e).lower() or "not found" in str(e).lower():
            # Default repo doesn't exist — scan across all repos
            repos = list_repos()
            prs = []
            for r in repos:
                repo_name = f"{r['name']}" 
                try:
                    found = list_prs(repo=repo_name, state=state)
                    for pr in found:
                        pr["_repo"] = repo_name
                    prs.extend(found)
                except Exception:
                    continue
        else:
            raise
    if not prs:
        return "No open pull requests found across your repos."
    lines = [f"Open Pull Requests ({len(prs)}):"]
    for pr in prs:
        repo_tag = f" [{pr['_repo']}]" if pr.get("_repo") else ""
        lines.append(f"  #{pr['number']}{repo_tag} {pr['title']}\n  {pr.get('url', '')}")
    return "\n".join(lines)


def handle_list_issues(p):
    from github_skill import list_issues
    issues = list_issues(repo=p.get("repo"), state=p.get("state", "open"))
    if not issues:
        return "No open issues found."
    lines = [f"Open Issues ({len(issues)}):"]
    for issue in issues:
        lines.append(f"  #{issue['number']} {issue['title']}\n  {issue.get('url', '')}")
    return "\n".join(lines)


def handle_create_issue(p):
    from github_skill import create_issue
    title = p.get("title", "")
    if not title:
        return "I need an issue title."
    result = create_issue(title, p.get("body", ""), p.get("repo"))
    return f"Issue created: {title}\n{result.get('url', '')}"


def handle_ci_status(p):
    from github_skill import get_workflow_status
    runs = get_workflow_status(repo=p.get("repo"), limit=5)
    if not runs:
        return "No CI runs found."
    lines = ["CI/CD Status:"]
    for r in runs:
        status = r.get("conclusion") or r.get("status", "?")
        lines.append(f"  {r.get('workflowName','?')} - {status}\n  {r.get('url','')}")
    return "\n".join(lines)


def handle_list_repos(p):
    from github_skill import list_repos
    repos = list_repos()
    if not repos:
        return "No repositories found."
    lines = [f"Your Repos ({len(repos)}):"]
    for r in repos:
        vis = "private" if r.get("isPrivate") else "public"
        lines.append(f"  [{vis}] {r['name']} - {r.get('description','')[:60]}")
    return "\n".join(lines)


def handle_run_digest(p):
    import subprocess
    result = subprocess.run(
        ["python3", os.path.join(ROOT, "digest.py")],
        capture_output=True, text=True
    )
    if result.returncode == 0:
        return "Digest complete. Check your Slack for the evening briefing."
    return f"Digest failed:\n{result.stderr[:500]}"


def handle_ask_ai(p):
    from openrouter_skill import chat_with_system
    prompt = p.get("prompt", "")
    system = p.get("system") or "You are OpenClaw, a helpful personal productivity assistant. Be concise and friendly."
    return chat_with_system(system, prompt)


def handle_help(p):
    return """OpenClaw - speak naturally. Examples:

Toggl:   start/stop timers, today's summary, list projects
Email:   check inbox, summarize, reply, search, send
Slack:   post messages, DM someone, list channels and members
GitHub:  list PRs, issues, CI status, create issue, list repos
Digest:  run your personalized evening briefing
AI:      ask anything - any phrasing works"""


ACTIONS = {
    "start_timer": handle_start_timer,
    "stop_timer": handle_stop_timer,
    "current_timer": handle_current_timer,
    "today_summary": handle_today_summary,
    "recent_entries": handle_recent_entries,
    "list_projects": handle_list_projects,
    "check_inbox": handle_check_inbox,
    "summarize_last_email": handle_summarize_last_email,
    "summarize_inbox": handle_summarize_inbox,
    "summarize_inbox_to_slack": handle_summarize_inbox_to_slack,
    "search_email": handle_search_email,
    "send_email": handle_send_email,
    "reply_email": handle_reply_email,
    "post_slack": handle_post_slack,
    "send_dm": handle_send_dm,
    "list_channels": handle_list_channels,
    "list_members": handle_list_members,
    "summarize_slack": handle_summarize_slack,
    "list_prs": handle_list_prs,
    "list_issues": handle_list_issues,
    "create_issue": handle_create_issue,
    "ci_status": handle_ci_status,
    "list_repos": handle_list_repos,
    "run_digest": handle_run_digest,
    "ask_ai": handle_ask_ai,
    "help": handle_help,
}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(handle_help({}))
        sys.exit(0)

    user_input = " ".join(sys.argv[1:])

    lower = user_input.lower().strip()
    if lower in ("help", "h", "?", "commands", "what can you do"):
        print(handle_help({}))
        sys.exit(0)

    slack_words = ("slack message", "slack messages", "slack history", "slack channel", "messages in slack", "recent slack", "last slack")
    if any(w in lower for w in slack_words) and any(w in lower for w in ("summarize", "summary", "show", "get", "last", "recent")):
        try:
            n = next((int(t) for t in lower.split() if t.isdigit()), 10)
        except Exception:
            n = 10
        print(handle_summarize_slack({"limit": n}))
        sys.exit(0)

    # Fast-path: "summarize email/inbox ... slack/post" -> summarize_inbox_to_slack
    email_words = ("email", "inbox", "emails", "mail")
    to_slack_words = ("slack", "post", "send to slack", "post to slack", "post on slack")
    if any(w in lower for w in ("summarize", "summary")) and any(w in lower for w in email_words) and any(w in lower for w in to_slack_words):
        try:
            n = next((int(t) for t in lower.split() if t.isdigit()), 10)
        except Exception:
            n = 10
        print(handle_summarize_inbox_to_slack({"limit": n}))
        sys.exit(0)

    try:
        parsed = parse_command(user_input)
        action = parsed.get("action", "ask_ai")
        params = parsed.get("params", {})
        handler = ACTIONS.get(action, handle_ask_ai)
        if action not in ACTIONS:
            params = {"prompt": user_input}
        print(handler(params))
    except json.JSONDecodeError:
        print(handle_ask_ai({"prompt": user_input}))
    except Exception as e:
        print(f"Error: {e}")
