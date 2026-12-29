# Chapters

Each chapter adds one idea to the agent before it. Each is one file you can read from top to bottom, with a README, a diagram and tests that run without a model. Read them in order: each assumes only the ones before it, and basic Python.

**Start here:** [chapter 0](00_basics/README.md) explains what a model server, a token, the context window and a tool call are. Skip it if you know.

### Part 1: a working agent

| # | Chapter | New idea |
|---|---|---|
| 0 | [Before you start](00_basics/README.md) | Messages, tokens, the context window and tool calls |
| 1 | [The loop](01_loop/README.md) | A model, one tool and a loop make an agent |
| 2 | [Four tools](02_tools/README.md) | Adding a tool means adding a function and a schema. Introduces Pydantic |
| 3 | [Streaming and events](03_events/README.md) | The loop reports; the screen listens |
| 4 | [Providers and local models](04_providers/README.md) | One message format, many vendors, shown with text and images |
| 5 | [Hooks and permissions](05_hooks/README.md) | Change behavior around the loop, not inside it |

### Part 2: the shape of the real code

| # | Chapter | New idea |
|---|---|---|
| 6 | [Typed messages](06_types/README.md) | Check data where it enters; save and resume a conversation |
| 7 | [Streaming from real servers](07_streaming/README.md) | Collect a stream in one place, and survive each server's habits |
| 8 | [Async](08_async/README.md) | Run calls together, stop cleanly, and answer every call. Introduces `async` |
| 9 | [Know your model](09_models/README.md) | Write down what you know about a model, then measure it |

After chapter 9, the [tour of the packages](../docs/codebase.md) shows where each idea lives in Sheru, and how to add a feature.

### Part 3: measuring

| # | Chapter | New idea |
|---|---|---|
| 10 | [Measuring an agent](10_evals/README.md) | Hidden tests, several attempts, and an interval decide, not a few tries by hand |

### Part 4: long work

| # | Chapter | New idea |
|---|---|---|
| 11 | [The context budget](11_context_budget/README.md) | Count tokens, cap output, keep the prefix stable |
| 12 | [Compaction](12_compaction/README.md) | Elide first, summarize second, never split a call from its result |
| 13 | [Sessions](13_sessions/README.md) | An append-only tree gives resume, crash repair and branching |
| 14 | [Skills and memory](14_skills/README.md) | List knowledge cheaply; load it when needed |

### Part 5: more than one agent, more than your own tools

| # | Chapter | New idea |
|---|---|---|
| 15 | [Two models](15_two_models/README.md) | A stronger model as a tool the working model calls |
| 16 | [Subagents](16_subagents/README.md) | A fresh context is the feature: the parent gets one answer |
| 17 | [MCP](17_mcp/README.md) | One tool can stand in for a hundred |

Chapter 18, on ablations, is [planned](../docs/specs/07-chapters.md#the-path).

**Which code each chapter starts from.** Chapters 1 to 4 are separate small agents. Chapter 5 starts from chapter 2's four tools. From chapter 6 on, each chapter starts from the one before, except chapter 10, whose `bench.py` measures chapter 9's agent; chapter 11 continues from chapter 9. Each README shows only what is new.

> **Safety.** Chapters 1 to 4 run commands written by a model, without asking you. They start in an empty temporary folder, but that does not confine them. From chapter 5 on, the agent asks before risky actions, and works in the folder you start it from. Chapters 6 to 9 and 11 to 17 also save the conversation there, in `.chapterN.jsonl`. Chapter 10's bench runs chapter 9's agent without asking, in a temporary copy of each task.

## Setup

You need [uv](https://docs.astral.sh/uv/) and a server that speaks OpenAI's API and supports tool calling, such as Ollama, LM Studio or `mlx_lm.server`. A local model needs no API key. With [Ollama](https://ollama.com), for example:

```bash
OLLAMA_CONTEXT_LENGTH=32768 ollama serve     # in a terminal of its own; leave it running
ollama pull qwen3:8b                         # a small model that can call tools
uv run chapters/01_loop/agent.py             # in the repository
```

The chapters find the server and the model by themselves. To use another server or model, set these:

| Variable | Default | Meaning |
|---|---|---|
| `SHERU_BASE_URL` | `http://localhost:11434/v1` (Ollama) | Your server. LM Studio normally uses port 1234 and `mlx_lm.server` port 8080 |
| `SHERU_MODEL` | The first model the server lists | Which model to use. Set it if you have several |
| `SHERU_API_KEY` | none | Only for servers that need one |
| `SHERU_IMAGES` | off | Chapter 4: set to `1` to give the agent a `look` tool for PNG files. Only for models that accept images |

From chapter 9, settings about the model itself, such as its context size, go in `model.toml` in the folder you work in. Run `agent.py check` there first: it measures what your server really keeps.

**With Ollama, raise the context length**, as above. Its default may be too small for an agent.

To check that your model can call tools reliably:

```bash
uv run scripts/live_check.py --server ollama
```

## Tests

The chapter tests use a scripted model, so they need no server:

```bash
uv run pytest chapters
```
