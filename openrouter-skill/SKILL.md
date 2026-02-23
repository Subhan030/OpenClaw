---
name: openrouter
description: >
  Chat with any AI model (GPT-4o, Claude, Llama, Mistral, Gemini and more)
  through OpenRouter's unified API. Use for creative writing, summarization,
  analysis, coding help, or any AI-powered task. Use when the user asks to
  "ask AI", "use GPT-4", "chat with Claude", "use Llama", or wants AI assistance.
metadata: {"openclaw": {"requires": {"env": ["OPENROUTER_API_KEY"]}, "emoji": "", "primaryEnv": "OPENROUTER_API_KEY", "user-invocable": true}}
---

## OpenRouter Skill

Access **any AI model** through a single, OpenAI-compatible API.
OpenRouter routes requests to providers like OpenAI, Anthropic, Meta, Mistral, Google, and more.

### When to invoke
- User wants to chat with an AI → call `chat(prompt)` or `chat_with_system(system, user)`
- User needs multi-turn conversation → call `chat_with_history(messages)`
- User wants a long streamed response → call `stream_response(prompt)`
- User asks what AI models are available → call `list_models()`

### Available functions (in `openrouter_skill.py`)

| Function | Args | Returns |
|---|---|---|
| `chat(prompt, model)` | prompt (required), model (optional) | Assistant reply string |
| `chat_with_system(system_prompt, user_prompt, model)` | system + user required | Assistant reply string |
| `chat_with_history(messages, model)` | messages list required | Assistant reply string |
| `stream_response(prompt, model)` | prompt (required) | Generator of string chunks |
| `list_models(free_only)` | free_only (default False) | List of model dicts |

### Default model
Set `OPENROUTER_DEFAULT_MODEL` in `.env` to choose your preferred default.
If unset, defaults to `openai/gpt-4o-mini` (very fast, low cost).

### Recommended models

| Model ID | Best for |
|---|---|
| `openai/gpt-4o` | Advanced reasoning, coding |
| `openai/gpt-4o-mini` | Fast, cheap, everyday tasks |
| `anthropic/claude-3.5-sonnet` | Long documents, nuanced writing |
| `meta-llama/llama-3.3-70b-instruct` | Free, powerful open-source |
| `mistralai/mistral-7b-instruct` | Lightweight, free tier |
| `google/gemini-flash-1.5` | Multimodal, large context |

### Example interactions

```
User: "Ask AI to summarize this: [text]"
→ chat("Summarize this:\n[text]")

User: "Use Claude to rewrite this email professionally"
→ chat_with_system(
     "You are a professional email writer.",
     "Rewrite: [email text]",
     model="anthropic/claude-3.5-sonnet"
  )

User: "What AI models can I use?"
→ list_models()
→ list_models(free_only=True)  # Show only free models
```

### Environment variables
| Var | Default | Description |
|---|---|---|
| `OPENROUTER_API_KEY` | — | API key from [openrouter.ai/keys](https://openrouter.ai/keys) |
| `OPENROUTER_DEFAULT_MODEL` | `openai/gpt-4o-mini` | Default model for all calls |
