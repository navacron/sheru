# Research

Gathered 2026-12-25. Code findings come from reading the repositories at the commits named below. Benchmark figures come from blog posts and are labeled as such.

## learn-claude-code (commit `448c75b`)

- The current track has 17 lessons. `agents/` holds the older 12-lesson track; the current code is in `s01_agent_loop/` through `s17_goal_loop/`.
- Lesson 1 is a complete agent in 153 lines, with a loop of about 30. Later lessons keep the loop and add mechanisms around it.
- Lesson structure works well: problem, solution, step-by-step code, prompts to try, what comes next.
- The integrated lesson (`s15`) is one 3,346-line file with 26 built-in tools.

**Taken:** one idea per lesson, a recognizable loop, the lesson structure.
**Left:** a single integrated file, a large always-on tool list, and the later topics (cron, teams, worktrees, workflows, goal loops).

## Pi (commit `b4e3aa9`)

- `packages/agent/src/agent-loop.ts` (952 lines) handles streaming, tool execution and queued messages. It has no knowledge of files, terminals or storage. Behavior is injected through callbacks such as `beforeToolCall`, `afterToolCall`, `prepareNextTurn` and `finishTurn`.
- The default tools are `read`, `bash`, `edit` and `write`. `grep`, `find` and `ls` exist but are optional.
- Tool output is capped at 2,000 lines or 50 KB. For truncated shell output, the full text goes to a temporary file.
- If any call in a batch is marked sequential, the whole batch runs sequentially. Otherwise calls run in parallel.
- Tool calls in a response cut off by the output limit are failed, not run.
- Compaction starts when context exceeds the window minus a 16,384-token reserve. It keeps about 20,000 recent tokens and writes a structured summary.
- Skills appear in the prompt as name, description and path. The model reads the file when it needs it.
- **Pi supports MCP.** By default, MCP tools are not declared to the model. It reaches them through scripts (`codemode`) or, optionally, `tool_search`.
- **Subagents** are an example extension, not built in. **Permissions** are not built in; Pi's README recommends containers.

## Published measurements

All of these are secondary sources. Treat them as direction, not as targets we have verified.

| Finding | Source |
|---|---|
| First model call, input tokens: Pi 1,972, Codex 11,308, Claude Code 27,011 | [Summary of the HarnessTax study][projedefteri] |
| Cold "hello" request: Pi 2,768, OpenCode 12,374, Claude Code 28,407. Tool definitions outweigh the system prompt in Claude Code and OpenCode | [TITANCODE][titancode] |
| Startup overhead on DeepSeek V4.1 Flash: Claude Code 1,161, Pi 1,474, Codex 8,716. Tokens per solved task: Pi 17,290, Claude Code 21,058 | [Eishan Lawrence][lawrence] |
| SWE-bench Lite with Claude Fable 5: Pi 96.7% at $0.67 per attempt, Claude Code 97.8% at $1.33 | [Summary of HarnessTax][projedefteri] |
| Average harness effect on success: about ±2% on SWE-bench Lite, ±5% on Terminal-Bench 2.0 | [Summary of HarnessTax][projedefteri] |
| Rule-based elision before summarization was the most efficient context strategy across 176 settings (arXiv 2609.20804) | [Same article][projedefteri] |

**These sources conflict.** Claude Code's startup cost is about 27,000-28,000 tokens in two and 1,161 in the third. Version, configuration and model differ, and we have not explained the gap. This is why Sheru measures Pi itself.

**What we conclude:** the model decides most of the score, while the harness has a larger effect on cost. A small fixed prompt matters because it is sent on every call.

## Local models on a 24 GB M2

- No source we read tested this exact machine. Reported speeds come from faster chips.
- Prompt size matters even more locally. One [nine-harness laptop comparison][projedefteri] reports waits before the first token from 12 to 226 seconds.
- [One setup guide][gist] ran Pi with Qwen3.5-9B 4-bit (about 6 GB) on `mlx_lm.server`, and it used a shell tool correctly. The same model in another harness, with a 16,600-token prompt, stopped without answering. That is one run each.
- [LLMCheck][llmcheck] reports that Ollama defaults to a 4,096-token context, which must be raised for agent use.
- We found no measured tool-calling reliability rates. Sheru will run its own test before recommending a model.

## Tooling checked

- **MCP Python SDK** (PyPI `mcp` 2.4.1): its `Client` supports the older `initialize` handshake and the stateless `2026-07-28` revision.
- **Harbor** (PyPI `harbor` 0.31.0): includes a Pi agent. Custom agents are given as `module.path:ClassName`. Its registry lists `terminal-bench@2.0` (89 tasks), `terminal-bench-sample@2.0` (10 tasks) and `swebench-verified@1.0` (500 tasks).

## Not verified

- The original HarnessTax report and arXiv paper; we read only an article about them.
- Whether Terminal-Bench and SWE-bench images run acceptably on an ARM Mac.
- Real memory use and speed of any local model on the target machine.
- Pi's current token use with the models we will test.

[projedefteri]: https://projedefteri.com/en/blog/coding-agent-harness-cost-comparison/
[titancode]: https://titancode.pl/en/blog/claude-code-vs-opencode-vs-pi
[lawrence]: https://www.eishanlawrence.com/blog/harness-efficiency-bench-v2
[gist]: https://gist.github.com/freibergergarcia/fd93b2e2bf557b5d44985b0985c9e43a
[llmcheck]: https://llmcheck.net/blog/best-local-llm-for-coding-mac/
