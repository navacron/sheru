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

**M1: done.** The offline tests pass, and the live check passed on a local and a hosted model.

| Date | Model | Server | Result |
|---|---|---|---|
| 2026-12-25 | `qwen-local` (Qwen4-35B-A3B, UD-Q4_K_M GGUF) | OpenAI-compatible at `127.0.0.1:8000/v1` | 3 of 3 passed, about 1.4 s and 90 output tokens each |
| 2026-12-25 | `claude-haiku-5-5` | Anthropic API | 1 of 1 passed, 2.0 s, 1,157 new + 565 cached tokens in, 142 out |

Still worth doing by hand: each chapter's "Try it" prompts once. Chapters read `SHERU_BASE_URL` and `SHERU_MODEL` from the environment, not command-line flags.

`--server` and `OpenAICompatProvider` take either the base URL (`.../v1`) or the full endpoint (`.../v1/chat/completions`).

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
