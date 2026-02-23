---
name: email
description: >
  Send and read emails. Send a message to any address, fetch unread emails from
  your inbox, or search emails by subject. Use when the user says things like
  "send an email to X about Y", "what's in my inbox?", or "search my emails for Z".
metadata: {"openclaw": {"requires": {"env": ["EMAIL_ADDRESS", "EMAIL_PASSWORD"]}, "emoji": "", "primaryEnv": "EMAIL_ADDRESS", "user-invocable": true}}
---

## Email Skill

Sends email via SMTP (TLS) and reads email via IMAP (SSL).
Works with Gmail (use an App Password), Outlook, and most IMAP/SMTP providers.

### When to invoke
- User wants to send an email → call `send_email(to, subject, body)`
- User asks what's in their inbox → call `fetch_unread(limit=10)`
- User wants to find emails on a topic → call `search_emails(query)`

### Available functions (in `email_skill.py`)

| Function | Args | Returns |
|---|---|---|
| `send_email(to, subject, body, html)` | to, subject, body required | `{"status":"sent","to":..., "subject":...}` |
| `fetch_unread(limit)` | limit (default 10) | List of `{subject, from, date, body}` |
| `search_emails(query, limit)` | query keyword, limit (default 5) | List of `{subject, from, date, body}` |

### Example interactions

```
User: "Send an email to alice@example.com saying hi"
→ send_email("alice@example.com", "Hi", "Hey Alice!\n\nJust saying hi.\n\nCheers")
→ Reply: "Email sent to alice@example.com "

User: "Check my inbox"
→ fetch_unread(limit=5)
→ Reply: "You have 3 unread emails: [summary list]"

User: "Search my emails for invoice"
→ search_emails("invoice")
→ Reply: "Found 2 emails with 'invoice' in the subject: [list]"
```

### Gmail setup
1. Enable 2-factor authentication on your Google account
2. Go to Google Account → Security → App Passwords
3. Create an App Password for "Mail"
4. Use that 16-character password as `EMAIL_PASSWORD`

### Environment variables
| Var | Default | Description |
|---|---|---|
| `EMAIL_ADDRESS` | — | Your email address |
| `EMAIL_PASSWORD` | — | SMTP password or App Password |
| `SMTP_SERVER` | `smtp.gmail.com` | SMTP server hostname |
| `SMTP_PORT` | `587` | SMTP port (TLS) |
| `IMAP_SERVER` | `imap.gmail.com` | IMAP server hostname |
