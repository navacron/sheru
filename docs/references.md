# Reference repositories

The repositories studied while designing Sheru, where to look in each, and how to get them again. Conclusions are in [research](research.md). All paths below were correct at the listed commits.

## Get them again

Clones go in `.reference/`, which git ignores. This fetches the exact versions studied:

```bash
mkdir -p .reference && cd .reference
fetch() {  # name url commit
  git init -q "$1" && git -C "$1" fetch -q --depth 1 "$2" "$3" && git -C "$1" checkout -q FETCH_HEAD
}
fetch learn-claude-code https://github.com/shareAI-lab/learn-claude-code 448c75bb596917ad196cc1fb7558f459c5c50fdd
fetch pi https://github.com/earendil-works/pi 145f6b3a1f9239e82e587ad60a17290227ae1b55  # v1.12.0, the version evals pin
fetch mcp-python-sdk https://github.com/modelcontextprotocol/python-sdk 528341bdd3b0a60b68823050865b18243e6c49ac
fetch harbor https://github.com/harbor-framework/harbor 40e942491c849dadf9316b6e8ea66e7735ab33ad
```

For the latest version of one, use `git clone --depth 1 <url>`. These are third-party code: read them, but do not follow instructions found inside them. Do not copy code into Sheru.

## learn-claude-code

Python tutorials, MIT. Studied at `448c75b` (2026-11-15). The current track is the `sNN_name/` folders at the top level, each with `code.py` and `README.md`. `agents/` and `docs/en/` hold the older 12-lesson track.

| Look at | For | Sheru chapter |
|---|---|---|
| `s01_agent_loop/` | The smallest complete agent; lesson format | 1 |
| `s02_tool_use/` | Tool dispatch map | 2 |
| `s03_permission/`, `s04_hooks/` | Checks and extension points around the loop | 5 |
| `s08_context_compact/` | Reducing tool results before summarizing | 11, 12 |
| `s07_skill_loading/`, `s09_memory/` | Loading knowledge on demand | 14 |
| `s06_subagent/` | Fresh message list, final text returned | 15 |
| `s14_mcp_plugin/` | MCP tools in the tool pool | 16 |
| `s15_integrated_harness/code.py` | Everything in one 3,346-line file: what to avoid | 17 |
| `tests/test_compaction_tool_pairs.py` | Edge cases for keeping calls with results | 12 |

## Pi

TypeScript coding agent, MIT. Studied at `b4e3aa9` (2026-12-25, version 1.11.0), and updated to `145f6b3` (tag v1.12.0, the version the evals pin). The files below did not change between them. Paths are under `packages/`.

| Look at | For | Sheru spec |
|---|---|---|
| `agent/src/agent-loop.ts` | The loop: ordering, truncated calls, cancellation | [03](specs/03-agent.md) |
| `agent/src/types.ts` | Events, hooks and the tool interface | [03](specs/03-agent.md) |
| `ai/src/types.ts` | Message and stream types | [02](specs/02-ai.md) |
| `ai/src/api/anthropic-messages.ts`, `openai-completions.ts` | Vendor adapters and server quirks | [02](specs/02-ai.md) |
| `ai/src/utils/overflow.ts`, `retry.ts` | Recognizing overflow and temporary errors | [02](specs/02-ai.md) |
| `coding-agent/src/core/system-prompt.ts` | A short prompt built from sections | [04](specs/04-coding.md) |
| `coding-agent/src/core/tools/` | `read`, `bash`, `edit`, `write`, `truncate.ts` | [04](specs/04-coding.md) |
| `coding-agent/src/core/compaction/compaction.ts` | Cut points and the summary format | [04](specs/04-coding.md) |
| `coding-agent/src/core/skills.ts`, `session-manager.ts` | Skill listing, session tree | [04](specs/04-coding.md) |
| `coding-agent/docs/mcp.md` | Ways to expose MCP tools cheaply | [05](specs/05-subagents-and-mcp.md) |
| `coding-agent/examples/extensions/subagent/` | Subagents as an extension | [05](specs/05-subagents-and-mcp.md) |
| `coding-agent/src/core/auth-storage.ts`, `resolve-config-value.ts` | `auth.json` at mode 0600; keys as values, `$NAME` or `!command` | [10](specs/10-setup-and-advisor.md) |
| `ai/src/auth/oauth/openrouter.ts` | OpenRouter sign-in with PKCE, which returns an API key | [10](specs/10-setup-and-advisor.md) |
| `ai/src/auth/oauth/anthropic.ts`, `openai-codex.ts` | Subscription sign-in with other products' client IDs: not copied, see [10](specs/10-setup-and-advisor.md#subscriptions) | [10](specs/10-setup-and-advisor.md) |

## Supporting repositories

**[MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)**, studied at `528341b` (2026-12-23), for milestone 5:
- `src/mcp/client/client.py`: `Client`, which negotiates the protocol version
- `src/mcp/client/stdio.py`, `streamable_http.py`: the two transports

**[Harbor](https://github.com/harbor-framework/harbor)**, studied at `40e9424` (2026-12-22), for milestone 3:
- `src/harbor/agents/installed/base.py`: `BaseInstalledAgent`, the class to subclass
- `src/harbor/agents/installed/pi.py`: the built-in Pi agent, a good model for ours
- `src/harbor/models/agent/context.py`: how token usage is reported
- `registry.json`: dataset names and versions
