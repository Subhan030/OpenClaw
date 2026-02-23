import os
import requests
from openai import OpenAI

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_DEFAULT_MODEL = os.getenv("OPENROUTER_DEFAULT_MODEL", "mistralai/mixtral-8x7b-instruct")
_BASE_URL = "https://openrouter.ai/api/v1"


def _client():
    if not OPENROUTER_API_KEY:
        raise EnvironmentError("OPENROUTER_API_KEY is not set.")
    return OpenAI(api_key=OPENROUTER_API_KEY, base_url=_BASE_URL)


def _default_headers():
    return {"HTTP-Referer": "https://github.com/openclaw/skills", "X-Title": "OpenClaw"}


def chat(prompt, model=None):
    model = model or OPENROUTER_DEFAULT_MODEL
    response = _client().chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        extra_headers=_default_headers(),
    )
    return response.choices[0].message.content


def chat_with_system(system_prompt, user_prompt, model=None):
    model = model or OPENROUTER_DEFAULT_MODEL
    response = _client().chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        extra_headers=_default_headers(),
    )
    return response.choices[0].message.content


def chat_with_history(messages, model=None):
    model = model or OPENROUTER_DEFAULT_MODEL
    response = _client().chat.completions.create(
        model=model,
        messages=messages,
        extra_headers=_default_headers(),
    )
    return response.choices[0].message.content


def stream_chat(prompt, model=None):
    model = model or OPENROUTER_DEFAULT_MODEL
    stream = _client().chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        stream=True,
        extra_headers=_default_headers(),
    )
    for chunk in stream:
        delta = chunk.choices[0].delta
        if delta and delta.content:
            yield delta.content


def list_models(free_only=False):
    resp = requests.get(
        f"{_BASE_URL}/models",
        headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}"},
    )
    resp.raise_for_status()
    models = resp.json().get("data", [])
    if free_only:
        models = [m for m in models if ":free" in m.get("id", "")]
    return [{"id": m["id"], "context": m.get("context_length", 0)} for m in models[:20]]
