# 09. Roadmap

Packages and their chapters are built together. A chapter that is hard to explain usually means the design needs work.

| Milestone | Build | Chapters | Done when |
|---|---|---|---|
| **M1. Loop** | Workspace, `sheru-ai` with both adapters, `sheru-agent` | 1-4 | A script using `run_agent` completes a tool task on a local and a hosted model. The import and loop-size tests pass |
| **M2. Usable agent** | Core tools, permissions, basic chat, print and JSON modes, `doctor` | 5 | Sheru can make a small real change to its own repo. Fixed prompt is at most 1,500 tokens |
| **M3. Baseline** | Tier 1 tasks, Harbor adapter, first comparison with Pi (2a, then 2b if approved) | | A report exists with success and tokens for both |
| **M4. Long work** | Context manager, sessions, skills, notes | 6-9 | A task larger than the context window finishes, and a killed session resumes |
| **M5. Extension** | Subagents, MCP, ablations | 10-11 | Startup cost is the same with 5 or 100 MCP tools. Default settings follow ablation results |
| **M6. Proof** | Tuning, tier 2c, documentation | 12 | A parity report is published, whatever it shows |

**Why measure at M3?** Before the optional features exist, a gap from Pi can only come from the prompt, the tools or the loop. Later it would be hard to tell what caused it.

M2 uses a simple output cap. Until M4 there is no compaction, so a full context ends the run with a clear error.

## Status

**M1: built, live check pending.** The offline tests pass. `run_agent` has completed the check task against a stub server, but not yet against a real local or hosted model. To finish M1, run on a machine with a model:

```bash
uv sync
uv run pytest
uv run scripts/live_check.py --server ollama      # or lmstudio, mlx, or a URL
uv run scripts/live_check.py --anthropic claude-haiku-5-5   # hosted, paid
```

Record the model, server and result here. Also run each chapter's "Try it" prompts once.

## Open questions

| Question | Settled in |
|---|---|
| Which local model is reliable enough at tool calls on 24 GB? | M2, with `doctor` |
| Which hosted model for tier 2? Cheaper models allow more attempts | Before M3, your choice |
| Do benchmark images run acceptably on an ARM Mac? | M3, with 2a |
| Is one replacement per `edit` call enough, or are several better? | M3, from transcripts |
| Should `task` be on by default? | M5 |

## Your review

These choices are the most expensive to change later:

1. Four packages, with features attached by hooks ([01](01-architecture.md))
2. The message types and tool protocol ([02](02-ai.md), [03](03-agent.md))
3. One fixed `mcp` tool instead of declaring each tool ([05](05-subagents-and-mcp.md))
4. Standalone chapters that repeat code ([07](07-chapters.md))
5. Parity defined as same model, within 5 points of Pi ([08](08-evals.md))
