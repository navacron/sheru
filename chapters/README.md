# Chapters

Each chapter is one file you can read from top to bottom. It adds one idea to the agent before it.

| # | Chapter | New idea |
|---|---|---|
| 1 | [The loop](01_loop/README.md) | A model, one tool and a loop make an agent |
| 2 | [Four tools](02_tools/README.md) | Adding a tool means adding a function and a schema |
| 3 | [Streaming and events](03_events/README.md) | The loop reports; the screen listens |
| 4 | [Providers and local models](04_providers/README.md) | One message format, many vendors, shown with text and images |
| 5 | [Hooks and permissions](05_hooks/README.md) | Change behavior around the loop, not inside it |

Chapters 6 to 12 are [planned](../docs/specs/07-chapters.md).

> **Safety.** Chapters 1 to 4 run commands written by a model, without asking you. They start in an empty temporary folder, but that does not confine them. Chapter 5 asks before risky actions, and works in the folder you start it from.

## Setup

You need [uv](https://docs.astral.sh/uv/) and a server that speaks OpenAI's API and supports tool calling, such as Ollama, LM Studio or `mlx_lm.server`. A local model needs no API key.

| Variable | Default | Meaning |
|---|---|---|
| `SHERU_BASE_URL` | `http://localhost:11434/v1` (Ollama) | Your server. LM Studio normally uses port 1234 and `mlx_lm.server` port 8080 |
| `SHERU_MODEL` | The first model the server lists | Which model to use. Set it if you have several |
| `SHERU_API_KEY` | none | Only for servers that need one |
| `SHERU_IMAGES` | off | Chapter 4: set to `1` to give the agent a `look` tool for PNG files. Only for models that accept images |

**With Ollama, raise the context length**, for example with `OLLAMA_CONTEXT_LENGTH=32768 ollama serve`. Its default may be too small for an agent.

To check that your model can call tools reliably:

```bash
uv run scripts/live_check.py --server ollama
```

## Tests

The chapter tests use a scripted model, so they need no server:

```bash
uv run pytest chapters
```
