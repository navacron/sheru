# Chapters

Each chapter is one file you can read from top to bottom. It adds one idea to the agent before it.

| # | Chapter | New idea |
|---|---|---|
| 1 | [The loop](01_loop/README.md) | A model, one tool and a loop make an agent |
| 2 | [Four tools](02_tools/README.md) | Adding a tool means adding a function and a schema |
| 3 | [Streaming and events](03_events/README.md) | The loop reports; the screen listens |
| 4 | [Providers and local models](04_providers/README.md) | One message format, many vendors, shown with text and images |
| 5 | [Hooks and permissions](05_hooks/README.md) | Change behavior around the loop, not inside it |
| 6 | [Typed messages](06_types/README.md) | Check data where it enters; save and resume a conversation |
| 7 | [Streaming from real servers](07_streaming/README.md) | Collect a stream in one place, and survive each server's habits |
| 8 | [Async](08_async/README.md) | Run calls together, stop cleanly, and answer every call |
| 9 | [Know your model](09_models/README.md) | Write down what you know about a model, then measure it |
| 10 | [Measuring an agent](10_evals/README.md) | Hidden tests, several attempts, and an interval decide, not a few tries by hand |
| 11 | [The context budget](11_context_budget/README.md) | Count tokens, cap output, keep the prefix stable |
| 12 | [Compaction](12_compaction/README.md) | Elide first, summarize second, never split a call from its result |
| 13 | [Sessions](13_sessions/README.md) | An append-only tree gives resume, crash repair and branching |
| 14 | [Skills and memory](14_skills/README.md) | List knowledge cheaply; load it when needed |
| 15 | [Two models](15_two_models/README.md) | A stronger model as a tool the working model calls |
| 16 | [Subagents](16_subagents/README.md) | A fresh context is the feature: the parent gets one answer |
| 17 | [MCP](17_mcp/README.md) | One tool can stand in for a hundred |

**Chapters 1 to 5** build a usable agent. **Chapters 6 to 9** give it the shape of the real code, so that afterwards the [tour of the packages](../docs/codebase.md) makes sense, and you can add features to Sheru itself. **Chapter 10** shows how to tell whether a change helped: what a benchmark is, a small bench to run chapter 9's agent on, and how Sheru's own evals are run. No Python beyond the basics is assumed: Pydantic is introduced in chapter 2 and `async` in chapter 8.

**Chapters 11 to 14** make the agent last beyond one context window and one session, each starting from the chapter before. **Chapter 15** starts from chapter 14 and adds a second, stronger model as an advisor. **Chapter 16** starts from chapter 15 and adds subagents. **Chapter 17** starts from chapter 16 and adds MCP servers, through one tool. Chapter 18, on ablations, is [planned](../docs/specs/07-chapters.md#the-path).

> **Safety.** Chapters 1 to 4 run commands written by a model, without asking you. They start in an empty temporary folder, but that does not confine them. From chapter 5 on, the agent asks before risky actions, and works in the folder you start it from. Chapters 6 to 9 and 11 to 17 also save the conversation there, in `.chapterN.jsonl`. Chapter 10's bench runs chapter 9's agent without asking, in a temporary copy of each task.

## Setup

You need [uv](https://docs.astral.sh/uv/) and a server that speaks OpenAI's API and supports tool calling, such as Ollama, LM Studio or `mlx_lm.server`. A local model needs no API key.

| Variable | Default | Meaning |
|---|---|---|
| `SHERU_BASE_URL` | `http://localhost:11434/v1` (Ollama) | Your server. LM Studio normally uses port 1234 and `mlx_lm.server` port 8080 |
| `SHERU_MODEL` | The first model the server lists | Which model to use. Set it if you have several |
| `SHERU_API_KEY` | none | Only for servers that need one |
| `SHERU_IMAGES` | off | Chapter 4: set to `1` to give the agent a `look` tool for PNG files. Only for models that accept images |

From chapter 9, settings about the model itself, such as its context size, go in `model.toml` in the folder you work in. Run `agent.py check` there first: it measures what your server really keeps.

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
