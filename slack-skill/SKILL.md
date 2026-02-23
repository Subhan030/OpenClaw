---
name: slack
description: >
  Send and read Slack messages. Post to any channel or your default channel,
  list available channels, and read recent message history.
  Use when the user says things like "send a Slack message to #dev",
  "post to general", "what's in #standup?", or "list my Slack channels".
metadata: {"openclaw": {"requires": {"env": ["SLACK_BOT_TOKEN"]}, "emoji": "", "primaryEnv": "SLACK_BOT_TOKEN", "user-invocable": true}}
---

## Slack Skill

Interacts with Slack via the official `slack-sdk` and a Bot Token.

### When to invoke
- User wants to post a message → call `send_message(channel, text)` or `send_to_default(text)`
- User asks what channels exist → call `list_channels()`
- User wants to read recent messages → call `get_channel_history(channel, limit)`
- User wants to verify the connection → call `get_bot_info()`

### Available functions (in `slack_skill.py`)

| Function | Args | Returns |
|---|---|---|
| `send_message(channel, text)` | channel, text | `{"status":"sent","channel":...,"ts":...}` |
| `send_to_default(text)` | text | Same as above |
| `list_channels(exclude_archived)` | exclude_archived (default True) | List of `{id, name, num_members}` |
| `get_channel_history(channel, limit)` | channel, limit (default 10) | List of `{user, text, ts}` |
| `get_bot_info()` | — | `{bot_name, team, user_id}` |

### Example interactions

```
User: "Post 'standup done' to #general"
→ send_message("#general", "standup done")
→ Reply: "Posted to #general "

User: "Send a Slack message to the team"
→ send_to_default("Team message here")

User: "What channels do I have on Slack?"
→ list_channels()
→ Reply: "#general (52 members), #dev (12 members), #random (50 members)..."

User: "Show me last 5 messages in #dev"
→ get_channel_history("#dev", limit=5)
```

### Slack App setup
1. Go to [api.slack.com/apps](https://api.slack.com/apps) → **Create New App**
2. Choose **From scratch** → give it a name → select your workspace
3. Under **OAuth & Permissions** → **Bot Token Scopes**, add:
   - `chat:write` — post messages
   - `channels:read` — list channels
   - `channels:history` — read message history
4. Click **Install App** → copy the **Bot User OAuth Token** (starts with `xoxb-`)
5. Invite the bot to your channels: `/invite @YourBotName`

### Environment variables
| Var | Default | Description |
|---|---|---|
| `SLACK_BOT_TOKEN` | — | Bot OAuth token (`xoxb-...`) |
| `SLACK_DEFAULT_CHANNEL` | `#general` | Default channel for `send_to_default()` |
