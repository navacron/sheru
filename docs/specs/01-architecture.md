# 01. Architecture

## The idea

An agent is a loop: send messages to a model, run the tools it asks for, append the results, repeat until it stops asking. Everything else in Sheru either feeds that loop or watches it.

## Packages

| Package | Import name | Owns | Must not know about |
|---|---|---|---|
| `sheru-ai` | `sheru_ai` | Messages, streaming, provider adapters, model profiles | Agents, files, terminal |
| `sheru-agent` | `sheru_agent` | Loop, events, hooks, tool registry | Vendors, files, terminal |
| `sheru-coding` | `sheru_coding` | Coding tools and every optional feature | Terminal rendering |
| `sheru-cli` | `sheru_cli` | Commands, rendering, approval prompts | Vendor details |

**Dependency rule:** `sheru_cli → sheru_coding → sheru_agent → sheru_ai`. A package may import any layer below it, never above. A test parses all imports and fails on a violation. Vendor SDKs may be imported only in `sheru_ai`, Typer and Rich only in `sheru_cli`, and the MCP SDK only in `sheru_coding`.

### Difference from the original diagram

The first sketch placed tools, context, permissions, MCP, subagents and memory *between* the runtime and the provider. Here they sit beside the loop and connect in two ways:

- **Tools** join the registry: file tools, `mcp`, `task`.
- **Hooks** run at fixed points: permissions before a tool runs, compaction before a request.

The loop never names a feature, so any feature can be removed by not registering it.

## One turn

```text
user prompt
  → before_request hook      (context manager may elide or compact)
  → provider.stream()        → ModelDelta events → terminal
  → assistant message added  → session store
  → no tool calls? done
  → before_tool hook         (permissions: allow or deny)
  → tool.run()
  → after_tool hook          (cap output)
  → tool results added       → session store
  → repeat
```

## Repository layout

```text
sheru/
├── README.md
├── pyproject.toml            uv workspace root
├── packages/
│   ├── sheru-ai/src/sheru_ai/
│   ├── sheru-agent/src/sheru_agent/
│   ├── sheru-coding/src/sheru_coding/
│   └── sheru-cli/src/sheru_cli/
├── chapters/
│   ├── 01_loop/              agent.py, README.md, test_agent.py
│   └── ...
├── evals/                    Harbor adapter, local tasks, reports
├── tests/                    cross-package: import rule, token budget
└── docs/
```

## Technology

Python 3.12+, uv, asyncio, Pydantic, Typer, Rich, SQLite (standard library), the Anthropic, OpenAI and MCP SDKs, and pytest. Any other runtime dependency needs a stated reason in the pull request that adds it.

## Principles

1. **The transcript is the state.** What the model saw can be rebuilt from stored messages.
2. **Every token is paid for repeatedly.** Fixed prompt text is sent on every call, so it must earn its place.
3. **Keep the prefix stable.** The system prompt and tool list do not change during a session, so prompt caches keep working.
4. **Errors are results.** A failed tool tells the model what went wrong. It does not crash the loop.
5. **Prefer plain code.** No plugin framework, dependency injection or metaclasses in v1. Extending Sheru means writing a tool or a hook.

## Requirements

| Request | Where it is met |
|---|---|
| Python, easy to understand and modify | Principles above; size limits in [03](03-agent.md) and [07](07-chapters.md) |
| Folder for step-by-step learning | [07 Chapters](07-chapters.md) |
| Layered like Pi: AI, loop, UI | Packages above; [02](02-ai.md), [03](03-agent.md), [06](06-cli.md) |
| Many vendors, especially local AI | [02: Providers](02-ai.md#providers), [02: Local models](02-ai.md#local-models) |
| Full production version | `packages/`, in the order given in [09](09-roadmap.md) |
| Token-efficient like Pi | [04: Token budget](04-coding.md#token-budget), [04: Context](04-coding.md#context) |
| Competitive on coding benchmarks | [08 Evals](08-evals.md) |
| Subagents and MCP | [05](05-subagents-and-mcp.md) |
| First-run setup, keys and sign-in; a cheap and a capable model together | [10](10-setup-and-advisor.md) |
| Sessions, skills, memory, permissions | [04](04-coding.md) |
| Suggested technology stack | Technology above |

## Not in v1

Cron, agent teams, worktrees, a workflow engine, a full-screen UI, MCP sign-in with OAuth, pasting images with Ctrl+V, Windows support, and third-party plugin packaging.
