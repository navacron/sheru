# 05. Subagents and MCP

Both features can fill the context they are meant to extend. Each therefore uses one small, fixed tool. Both live in `sheru-coding`, and the loop knows nothing about either.

## Subagents

**Status** (2026-12-27): `explore` and `worker` are built in [`subagents.py`](../../packages/sheru-coding/src/sheru_coding/subagents.py), off by default (`--subagents`, `/subagents on` in a chat, spec [06](06-cli.md)) until the M6 ablation decides. [Chapter 16](../../chapters/16_subagents/README.md) builds the same idea in one file. Custom types are not built yet.

A subagent is another call to `run_agent` with an empty history. The [advisor](10-setup-and-advisor.md#the-advisor), built first in M5, is a narrow form of one: it reads the parent's conversation, has no tools and uses another model. The benefit is isolation: a child can read thirty files, and the parent receives one paragraph.

```python
from typing import Literal

from pydantic import BaseModel


class TaskArgs(BaseModel):
    """Arguments of the `task` tool."""

    agent: Literal["explore", "worker"]
    prompt: str
```

`agent` also accepts the names of any custom agent types, fixed at startup.

| Type | Tools | Use |
|---|---|---|
| `explore` | `read`, and `bash` limited to the read-only list ([04](04-coding.md#permissions)), in either permission mode | Finding things in the codebase |
| `worker` | All core tools | A self-contained change |

### Rules

- **One level.** Children do not get the `task` tool.
- **Fresh context.** The child sees its system prompt and the task text, not the parent's conversation. The tool description tells the model to include everything the child needs.
- **Capped answer.** The final answer is limited to about 2,000 tokens. The full transcript is saved as a linked session.
- **Permissions carry over.** A `worker` uses the parent's permissions object, so it asks through the same approver, shares what was always allowed, and can never do more than the parent. `explore` is denied instead of asking: a call runs only if both the strict list (mode `ask`) and the guarded list allow it, so it also cannot read secrets. It has only `read` and `bash`. The `task` call itself is always allowed, since every step of the child is checked.
- **Parallelism.** `explore` tasks may run in parallel, up to the model's `max_parallel_requests`, which is 1 for local models. `worker` tasks run one at a time because they share the working folder. So `is_sequential` returns true for a `worker` call and false for `explore`.
- **Limits.** 50 turns by default. Reaching the limit returns an error with the child's last text.
- **Cost is visible.** Child usage is added to the parent's total and shown separately. A child's events go to its own session, not to the parent's stream; the parent sees one `tool_update` line per child step.
- **Cancelling** the parent cancels its children.

### Custom types

A Markdown file in `~/.config/sheru/agents/` or, in a trusted project, `.sheru/agents/`:

```markdown
---
name: reviewer
description: Reviews a diff for bugs
tools: [read, bash]
model: inherit
---
Review the change described in the task. Report only problems you can explain.
```

## MCP

**Status** (2026-12-27): built in [`mcp.py`](../../packages/sheru-coding/src/sheru_coding/mcp.py), with `sheru mcp list`, `sheru mcp login` and `/mcp` in a chat (spec [06](06-cli.md)). It is off by default, like subagents, so a local model keeps a short prompt and few tools: `--mcp`, `mcp = true` in the user's `config.toml`, or `/mcp on` turns it on. While it is off, no tool, no prompt line and no server is added. The comparison of `search` and `direct` is still to be measured. [Chapter 17](../../chapters/17_mcp/README.md) builds the same idea in one file.

MCP servers often offer dozens of tools. Declaring them all can cost more than the rest of the prompt. Sheru declares one `mcp` tool and lets the model look up what it needs. With a 100-tool server, the `mcp` tool costs under 200 tokens and the server's prompt line about 20.

```python
from typing import Any, Literal

from pydantic import BaseModel


class McpArgs(BaseModel):
    """Arguments of the `mcp` tool."""

    action: Literal["search", "describe", "call"]
    server: str = ""  # optional for search
    tool: str = ""
    query: str = ""
    arguments: dict[str, Any] = {}
```

| Action | Returns |
|---|---|
| `search` | Up to 10 matching tools, grouped under each server's name: tool name and one-line description. Matching counts the query's words in each tool's name and description |
| `describe` | One tool's full description and argument schema |
| `call` | The tool's result, under the usual output cap. Files in it are saved, and the model gets their paths (below) |

The system prompt has one line per configured server, taken from configuration. It does not depend on whether the server has connected, so the prefix stays stable.

**Why not add tools to the list as they are found?** Tool definitions come at the front of the request, so changing them can invalidate the cached conversation. A fixed tool avoids that and works the same on every vendor and local server.

**The cost of this choice** is an extra step or two before the first call to a tool, and the vendor cannot enforce argument schemas. Sheru validates arguments itself and, on failure, returns the error with the schema. If a server has a few tools that you use constantly, mark it `direct` to declare them normally. Evals compare the two approaches.

### Configuration

The common `mcpServers` format, so existing entries can be copied:

```json
{
  "mcpServers": {
    "docs": {
      "url": "https://example.com/mcp",
      "headers": { "Authorization": "Bearer ${DOCS_TOKEN}" },
      "description": "Search the product documentation"
    },
    "db": {
      "command": "uvx",
      "args": ["example-db-mcp"],
      "exposure": "direct",
      "allow": ["list_tables"]
    }
  }
}
```

User file: `~/.config/sheru/mcp.json`. Project file: `.sheru/mcp.json`, loaded only for trusted projects, because a server entry is a command that runs on your machine. It is part of what trust covers, so changing it asks again. `allow` is honored only in the user file, and a project's server cannot replace one of yours with the same name.

Other fields: `disabled: true` keeps an entry but leaves it out, `env` and `cwd` for a command, `timeout` in seconds for one call (default 120), and `${NAME}` in any value, read from the environment so tokens stay out of the file. `type` is accepted and ignored, so entries copied from other tools load.

### Behavior

- Uses the official SDK's `Client` over stdio or streamable HTTP. The SDK handles both protocol generations.
- Servers connect on first use. `direct` servers connect at startup, with a 10-second limit.
- A failed server produces a clear tool error. Other servers keep working. After a crash or a call that times out, the next use starts the server again.
- A server's stderr goes to `~/.local/share/sheru/mcp-logs/NAME.log`, not to the screen; errors name the file.
- Server processes stop when the session ends. They run in a session of their own, so Ctrl+C stops the turn, not them.
- `search` and `describe` only read the server's list, so they run without asking. `call` asks in both permission modes, unless `allow` lists the tool. "Always" covers that one tool. In `-p` mode nothing can be approved, so a call that would ask is denied.
- `direct` tools are named `server__tool`, are checked against their schemas like `mcp` calls, and run one at a time.
- Tool descriptions and results are untrusted text. A server's claim that a tool is read-only does not grant permission.
- **Signing in.** An HTTP server that needs an API key gets it in `headers`, such as `"X-Royal-MCP-API-Key": "${ROYAL_MCP_KEY}"`. One that uses OAuth (discovery, dynamic client registration, PKCE, refresh, all from the SDK) is signed in to with `sheru mcp login NAME` or `/mcp login NAME`, which opens the browser. Tokens are kept in `~/.config/sheru/mcp-oauth/`, readable by you alone, and refreshed as needed. A server that needs a sign-in never opens a browser by itself: its tool error says which command to run. `"auth": "none"`, or an `Authorization` header of the entry's own, turns this off. `sheru mcp logout NAME` forgets the tokens and asks the server to revoke them.
- **Files in results are saved, not sent.** An image, audio, or binary file a tool returns, such as a generated image, is written to `.sheru/mcp-output/` in the project, which gets a `.gitignore` of its own. The result says where, with its type and size. An image in the conversation would be sent again with every later request, and a model without image input could not use it, so the model `read`s the file if it needs to look, and copies it where it belongs. At most 50 MB a file. A link a tool returns stays a link.
- **Permissions are keyed by server and tool,** as `mcp:server/tool`, for `direct` tools too. A direct name such as `docs__read__all` can be read two ways, so it never decides a permission. Two direct tools with the same name: the first is declared, and the other is reached through `mcp`.
- Not supported in v1: resources, prompts, sampling and elicitation.

## Acceptance tests

- **Isolation:** the parent transcript gains exactly one tool result per task.
- **Limits:** no nesting, a turn limit, and an answer cap.
- **Permissions:** `explore` cannot write, including through shell redirection.
- **Usage:** parent total equals its own usage plus its children's.
- **Fixed cost:** the prompt and tool definitions are the same size with a 5-tool server and a 100-tool server.
- **MCP over both transports,** using a small in-repo test server: search, describe, call, bad arguments, server crash, timeout.
- **Trust:** a project server does not start in an untrusted folder.
