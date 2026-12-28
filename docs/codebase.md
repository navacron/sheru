# A tour of the packages

This page is for when you have read the [chapters](../chapters/README.md) and want to read, or change, Sheru itself. It assumes chapters 1 to 9; [chapter 10](../chapters/10_evals/README.md) covers `evals/`. Each section links to the chapter that explains the idea, so you can go back when something looks unfamiliar.

## Where each idea lives

| Idea | Chapter | Package file |
|---|---|---|
| The loop: ask, run tools, repeat | [1](../chapters/01_loop/README.md) | [`sheru_agent/loop.py`](../packages/sheru-agent/src/sheru_agent/loop.py) |
| A tool is a function and an argument class | [2](../chapters/02_tools/README.md) | [`sheru_agent/tools.py`](../packages/sheru-agent/src/sheru_agent/tools.py), [`sheru_coding/files.py`](../packages/sheru-coding/src/sheru_coding/files.py), [`shell.py`](../packages/sheru-coding/src/sheru_coding/shell.py) |
| The loop reports events; the screen listens | [3](../chapters/03_events/README.md) | [`sheru_agent/events.py`](../packages/sheru-agent/src/sheru_agent/events.py), [`sheru_cli/render.py`](../packages/sheru-cli/src/sheru_cli/render.py) |
| One message format, an adapter per vendor | [4](../chapters/04_providers/README.md) | [`sheru_ai/openai_compat.py`](../packages/sheru-ai/src/sheru_ai/openai_compat.py), [`anthropic_provider.py`](../packages/sheru-ai/src/sheru_ai/anthropic_provider.py) |
| Hooks around the loop; permissions | [5](../chapters/05_hooks/README.md) | [`sheru_agent/hooks.py`](../packages/sheru-agent/src/sheru_agent/hooks.py), [`sheru_coding/permissions.py`](../packages/sheru-coding/src/sheru_coding/permissions.py), [`guard.py`](../packages/sheru-coding/src/sheru_coding/guard.py), [`output.py`](../packages/sheru-coding/src/sheru_coding/output.py) |
| Typed messages, checked where they enter | [6](../chapters/06_types/README.md) | [`sheru_ai/types.py`](../packages/sheru-ai/src/sheru_ai/types.py) |
| Collecting a stream; server habits | [7](../chapters/07_streaming/README.md) | `_Reply` and `_PartialCall` in [`openai_compat.py`](../packages/sheru-ai/src/sheru_ai/openai_compat.py) |
| Async: parallel calls, cancelling | [8](../chapters/08_async/README.md) | `_run_tools` in [`loop.py`](../packages/sheru-agent/src/sheru_agent/loop.py) |
| Model profiles and checks | [9](../chapters/09_models/README.md) | [`sheru_ai/local.py`](../packages/sheru-ai/src/sheru_ai/local.py), [`sheru_cli/config.py`](../packages/sheru-cli/src/sheru_cli/config.py), [`doctor.py`](../packages/sheru-cli/src/sheru_cli/doctor.py) |
| Measuring: hidden tests, attempts, intervals | [10](../chapters/10_evals/README.md) | [`evals/harbor_agent.py`](../evals/harbor_agent.py), [`report.py`](../evals/report.py) |
| The context budget and compaction | [11](../chapters/11_context_budget/README.md), [12](../chapters/12_compaction/README.md) | [`sheru_coding/context.py`](../packages/sheru-coding/src/sheru_coding/context.py) |
| Sessions: saved as they happen, resumed, branched | [13](../chapters/13_sessions/README.md) | [`sheru_coding/sessions.py`](../packages/sheru-coding/src/sheru_coding/sessions.py) |
| Skills, notes and folder trust | [14](../chapters/14_skills/README.md) | [`sheru_coding/skills.py`](../packages/sheru-coding/src/sheru_coding/skills.py) |
| Typing while the agent works | — | [`sheru_cli/lines.py`](../packages/sheru-cli/src/sheru_cli/lines.py) |
| The advisor: a second model as a tool | 15 (planned) | [`sheru_coding/advisor.py`](../packages/sheru-coding/src/sheru_coding/advisor.py) |
| Subagents: the `task` tool, `explore` and `worker` | [16](../chapters/16_subagents/README.md) | [`sheru_coding/subagents.py`](../packages/sheru-coding/src/sheru_coding/subagents.py) |
| MCP servers: the `mcp` tool, `mcp.json`, `direct` tools | [17](../chapters/17_mcp/README.md) | [`sheru_coding/mcp.py`](../packages/sheru-coding/src/sheru_coding/mcp.py) |
| Setup, keys and sign-in | 15 (planned) | [`sheru_cli/first_run.py`](../packages/sheru-cli/src/sheru_cli/first_run.py), [`auth.py`](../packages/sheru-cli/src/sheru_cli/auth.py), [`signin.py`](../packages/sheru-cli/src/sheru_cli/signin.py) |

## Four layers

![Four layers: sheru-cli on sheru-coding on sheru-agent on sheru-ai](images/layers.svg)

Each package is a layer, and may import only from the layers below it. [`tests/test_architecture.py`](../tests/test_architecture.py) checks every import, and also that only `sheru-ai` imports vendor libraries and only `sheru-cli` imports Typer and Rich. So:

- **`sheru-ai`** knows about models and nothing else. It could be used for a chatbot.
- **`sheru-agent`** knows how to run a loop with tools and hooks, but not which tools. It has no file or shell code.
- **`sheru-coding`** is the coding agent: the four tools, permissions, the prompt, and `CodingAgent`, which puts them together.
- **`sheru-cli`** is the terminal: options, configuration, rendering, approval questions and `doctor`.

When you add something, the first question is which layer it belongs to. If it would need to import from above, it is in the wrong place.

## One message, start to finish

What happens when you type `fix the failing test` in `sheru`:

1. **[`sheru_cli/main.py`](../packages/sheru-cli/src/sheru_cli/main.py)** reads the line, attaches any images, and calls `CodingAgent.prompt(text)`. It runs that with `asyncio.Runner`, so Ctrl+C cancels it ([chapter 8](../chapters/08_async/README.md)).
2. **[`sheru_coding/agent.py`](../packages/sheru-coding/src/sheru_coding/agent.py)**: `CodingAgent` was built with the provider, the model's profile, the core tools, and two hooks, `Permissions` and `OutputCap`. `prompt` calls `run_agent`.
3. **[`sheru_agent/loop.py`](../packages/sheru-agent/src/sheru_agent/loop.py)**: `run_agent` adds a `UserMessage`, then loops. Each turn it builds a `ModelRequest` and reads `provider.stream(request)`. Deltas become `ModelDelta` events; the final `MessageDone` gives the `AssistantMessage`.
4. **[`sheru_ai/openai_compat.py`](../packages/sheru-ai/src/sheru_ai/openai_compat.py)** (or the Anthropic adapter) turns the request into the vendor's format, streams the reply, and collects it with `_Reply` ([chapter 7](../chapters/07_streaming/README.md)).
5. **Back in the loop**, each tool call is checked by `_why_not`: was the reply cut off, does the tool exist, are the arguments valid, do the hooks allow it? `Permissions.before_tool` may ask you, through the CLI's approver. Allowed calls run, together if every tool says it may run in parallel.
6. **Every call gets a `ToolResultMessage`**, even on error or cancel, then the loop asks the model again. When a reply has no tool calls, the loop ends with `AgentEnd`.
7. **Throughout, the loop calls `emit(event)`.** The CLI's `ChatDisplay` in [`render.py`](../packages/sheru-cli/src/sheru_cli/render.py) turns events into what you see. With `--json`, each event is printed with `model_dump_json()` instead.

## Python you will meet

| You see | It means | Explained in |
|---|---|---|
| `class X(BaseModel)` | Data with checked fields | [Chapter 2](../chapters/02_tools/README.md#code) |
| `type: Literal["text"] = "text"` | A label, so a union can be read back | [Chapter 6](../chapters/06_types/README.md#pydantic-a-step-further) |
| `Message = UserMessage \| AssistantMessage \| ToolResultMessage` | Any one of these classes | Chapter 6 |
| `images: list[ImageBlock] = []` | A safe default: Pydantic copies it | Chapter 6 |
| `message.model_copy(update={...})` | A changed copy; the original stays | Chapter 6, production section |
| `delta.model_extra` | Fields a class did not declare | [Chapter 7](../chapters/07_streaming/README.md#code) |
| `async def`, `await`, `TaskGroup`, `CancelledError` | Work that can wait, overlap and be stopped | [Chapter 8](../chapters/08_async/README.md#async-in-five-minutes) |
| `aclosing(provider.stream(...))` | `async with` for a generator: always closed | Chapter 8, production section |
| `class Provider(Protocol)` | Any object with these methods, inherited or not | Chapter 6, production section |
| `class FunctionTool[Args: BaseModel]` | A class that works with any argument class | Chapter 6, production section |
| `@dataclass` | An in-program object, not saved or sent | Chapter 6, production section |
| `ConfigDict(extra="forbid")`, `Field(ge=...)` | Settings and limits on a Pydantic class | [Chapter 9](../chapters/09_models/README.md#code) |

## Recipes

Each recipe says where the code goes and how to test it. Every test runs offline: `FakeProvider` in [`sheru_ai/fake.py`](../packages/sheru-ai/src/sheru_ai/fake.py) plays back scripted replies, one per request, and records each request it receives. `reply(...)` builds a scripted reply from text and `ToolCall`s.

Run everything with `uv run pytest`, and `uv run ruff check .` for lint.

### Add a tool

A tool is an argument class, an async function, and a `FunctionTool` that joins them, as in [chapter 2](../chapters/02_tools/README.md). This one counts the lines in a file:

```python
from pydantic import BaseModel, Field
from sheru_agent import FunctionTool, ToolContext, ToolOutput


class CountArgs(BaseModel):
    path: str = Field(description="A file, relative to the project")


async def count_lines(args: CountArgs, ctx: ToolContext) -> ToolOutput:
    path = ctx.cwd / args.path
    if not path.is_file():
        return ToolOutput(text=f"No file named {args.path}", is_error=True)
    return ToolOutput(text=f"{len(path.read_text().splitlines())} lines")


def count_tool() -> FunctionTool[CountArgs]:
    return FunctionTool(
        "count_lines", "Count the lines in a text file.", CountArgs, count_lines, sequential=False
    )
```

1. **Put it in `sheru-coding`**, in a new file or next to similar tools, and add it to the list in `core_tools` in [`agent.py`](../packages/sheru-coding/src/sheru_coding/agent.py).
2. **Decide `sequential`.** `False` only if the tool changes nothing, so several calls may run at once ([chapter 8](../chapters/08_async/README.md)).
3. **Teach permissions about it.** There are two `decide` functions, one per mode: in [`permissions.py`](../packages/sheru-coding/src/sheru_coding/permissions.py) for the strict `ask` mode, and in [`guard.py`](../packages/sheru-coding/src/sheru_coding/guard.py) for `guarded`, the default. Both ask about any tool they do not know, and with no one to ask, deny it. For a read-only tool that takes a path, add a `case` to each. The strict one allows it inside the project and asks outside it; the guarded one allows it anywhere except files that may hold secrets:

   ```python
           # permissions.py
           case "count_lines":
               return (*check_path(cwd, args["path"], writing=False), f"count_lines {args['path']}")
           # guard.py
           case "count_lines":
               return check_read(cwd, args["path"])
   ```
4. **Check the budget.** Every tool's description is sent with every request. `test_fixed_prompt_fits_the_budget` in [`sheru-coding/tests/test_agent.py`](../packages/sheru-coding/tests/test_agent.py) fails if the prompt and tools pass 1,500 tokens. A new core tool should earn its tokens: say in the pull request what it does that `bash` cannot.
5. **Test it through the loop**, with a scripted call:

```python
from sheru_ai import FakeProvider, ToolCall, reply
from sheru_coding import CodingAgent


async def test_count_lines(tmp_path):
    (tmp_path / "a.txt").write_text("one\ntwo\n")
    provider = FakeProvider(
        reply(ToolCall(id="c1", name="count_lines", arguments={"path": "a.txt"})),
        reply("Two lines."),
    )
    events = []

    async def emit(event):
        events.append(event)

    agent = CodingAgent(provider, MODEL, tmp_path, None, emit)
    await agent.prompt("how long is a.txt?")
    assert agent.messages[2].text == "2 lines"
```

`MODEL` is any `ModelProfile`, such as `ModelProfile(id="fake", context_window=10_000, max_output_tokens=1_000)`. The approver is `None`, so anything that would ask is denied: without step 3, this test fails with a denial. That is also a useful test to keep.

### Add a hook

A hook changes what the loop does without touching it ([chapter 5](../chapters/05_hooks/README.md)). Subclass `Hooks` from [`sheru_agent/hooks.py`](../packages/sheru-agent/src/sheru_agent/hooks.py), override only what you need, and add it to the `hooks` list in `CodingAgent`. The hook points are:

| Method | Called | Used for |
|---|---|---|
| `before_request(messages)` | before each request | compaction (M4) |
| `on_overflow(messages)` | when the provider says the context is too long | emergency shortening |
| `before_tool(call, tool)` | before each call runs; return a reason to refuse | permissions |
| `after_tool(call, output)` | after every call: one that ran, was refused, or raised an exception; return the output the model sees | output caps |
| `queued_messages()` | after each turn | messages typed while the agent works |

This one logs every call to a file:

```python
from pathlib import Path

from sheru_agent import Hooks, ToolOutput
from sheru_ai import ToolCall


class CallLog(Hooks):
    def __init__(self, path: Path) -> None:
        self.path = path

    async def after_tool(self, call: ToolCall, output: ToolOutput) -> ToolOutput:
        with self.path.open("a") as file:
            file.write(f"{call.name} {call.arguments} -> {'error' if output.is_error else 'ok'}\n")
        return output
```

Hooks run in list order, and a hook should do one thing. Test it the same way as a tool: a `FakeProvider` script, then look at what happened.

### Support a new local server, or set up a model

Most servers need no code: they speak OpenAI's API, so `OpenAICompatProvider` works with them. Measure first, with `sheru doctor` ([chapter 9](../chapters/09_models/README.md)), then put what you learned in `~/.config/sheru/config.toml`:

```toml
model = "myserver/qwen3-32b"

[providers.myserver]
kind = "openai-compat"
base_url = "http://localhost:9000/v1"

[models."myserver/qwen3-32b"]
context_window = 65536
max_output_tokens = 8192
image_input = false
extra_body = { chat_template_kwargs = { enable_thinking = false } }
```

- **A setting Sheru should know about** goes in `ModelProfile` in [`types.py`](../packages/sheru-ai/src/sheru_ai/types.py), then is used in the adapters. Server quirks belong in the profile, not in `if` statements: the profile's docstring says so.
- **A server that streams in a new way** is handled in `_Reply` in [`openai_compat.py`](../packages/sheru-ai/src/sheru_ai/openai_compat.py). Add a test to [`test_openai_compat.py`](../packages/sheru-ai/tests/test_openai_compat.py) that replays its chunks, as [chapter 7's tests](../chapters/07_streaming/test_agent.py) do.
- **A server you want built in**, with a short name such as `ollama/`, goes in `LOCAL_SERVERS` in [`local.py`](../packages/sheru-ai/src/sheru_ai/local.py).

### Add a doctor check

Checks are numbered steps in `run_checks` in [`sheru_cli/doctor.py`](../packages/sheru-cli/src/sheru_cli/doctor.py). Each calls `ask` and then `say(passed, name, detail)`, where `passed` is `True`, `False`, or `None` for information only. A check that costs real money should be skipped when `resolved.paid` is true. The detail should say what to do about a failure, not only that it failed.

### Add a chat command

Slash commands are in [`sheru_cli/main.py`](../packages/sheru-cli/src/sheru_cli/main.py): add the name to `COMMANDS`, a line to `HELP`, and a branch to `handle_command`. Commands are a CLI matter, so they belong in `sheru-cli`. If one needs new behavior from the agent, add that to `CodingAgent` and call it from the command.

## Rules the tests enforce

| Rule | Checked by |
|---|---|
| Each layer imports only from those below | `tests/test_architecture.py` |
| `loop.py` stays under 300 lines | `tests/test_architecture.py` |
| Fixed prompt and core tools at most 1,500 tokens | `packages/sheru-coding/tests/test_agent.py` |
| Each chapter's `agent.py` runs offline under its tests | `chapters/*/test_agent.py` |

The specs in [`docs/specs/`](specs/) describe each layer in full. Start with [01 Architecture](specs/01-architecture.md).
