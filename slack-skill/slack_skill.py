import os
import time
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
SLACK_DEFAULT_CHANNEL = os.getenv("SLACK_DEFAULT_CHANNEL", "#general")

_USER_CACHE = {}


def _client():
    if not SLACK_BOT_TOKEN:
        raise EnvironmentError("SLACK_BOT_TOKEN is not set.")
    return WebClient(token=SLACK_BOT_TOKEN)


def send_message(channel, text):
    try:
        response = _client().chat_postMessage(channel=channel, text=text)
        return {"status": "sent", "channel": response["channel"], "ts": response["ts"]}
    except SlackApiError as e:
        raise RuntimeError(f"Slack API error: {e.response['error']}") from e


def send_to_default(text):
    return send_message(SLACK_DEFAULT_CHANNEL, text)


def list_channels(exclude_archived=True):
    try:
        response = _client().conversations_list(exclude_archived=exclude_archived)
        return [
            {"id": ch["id"], "name": ch["name"], "num_members": ch.get("num_members", 0)}
            for ch in response["channels"]
        ]
    except SlackApiError as e:
        raise RuntimeError(f"Slack API error: {e.response['error']}") from e


def get_channel_history(channel, limit=10):
    try:
        response = _client().conversations_history(channel=channel, limit=limit)
        return [
            {"user": msg.get("user", "bot"), "text": msg.get("text", ""), "ts": msg.get("ts", "")}
            for msg in response.get("messages", [])
        ]
    except SlackApiError as e:
        raise RuntimeError(f"Slack API error: {e.response['error']}") from e


def get_bot_info():
    response = _client().auth_test()
    return {
        "bot_name": response.get("user"),
        "team": response.get("team"),
        "user_id": response.get("user_id"),
    }


def _resolve_user_id(client, name):
    key = name.lower()
    if key in _USER_CACHE:
        return _USER_CACHE[key]
    for attempt in range(4):
        try:
            resp = client.users_list()
            for member in resp["members"]:
                n = member.get("name", "").lower()
                r = member.get("real_name", "").lower()
                _USER_CACHE[n] = member["id"]
                _USER_CACHE[r] = member["id"]
            if key in _USER_CACHE:
                return _USER_CACHE[key]
            raise RuntimeError(f"User '{name}' not found in workspace.")
        except SlackApiError as e:
            if e.response["error"] == "ratelimited":
                wait = int(e.response.headers.get("Retry-After", 5))
                time.sleep(wait)
            else:
                raise RuntimeError(f"Slack API error: {e.response['error']}") from e
    raise RuntimeError("Slack rate limit persists. Try again in a minute.")


def send_dm(user_identifier, text):
    client = _client()
    if user_identifier.startswith("U") and len(user_identifier) > 5:
        user_id = user_identifier
    else:
        user_id = _resolve_user_id(client, user_identifier)
    try:
        conv = client.conversations_open(users=[user_id])
        channel_id = conv["channel"]["id"]
        response = client.chat_postMessage(channel=channel_id, text=text)
        return {"status": "sent", "channel": channel_id, "ts": response["ts"], "to_user": user_identifier}
    except SlackApiError as e:
        raise RuntimeError(f"Slack API error: {e.response['error']}") from e


def list_members():
    try:
        resp = _client().users_list()
        return [
            {"id": m["id"], "name": m.get("name", ""), "real_name": m.get("real_name", ""), "is_bot": m.get("is_bot", False)}
            for m in resp["members"]
            if not m.get("deleted")
        ]
    except SlackApiError as e:
        raise RuntimeError(f"Slack API error: {e.response['error']}") from e
