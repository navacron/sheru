# 09. Roadmap

Packages and their chapters are built together. A chapter that is hard to explain usually means the design needs work.

| Milestone | Build | Chapters | Done when |
|---|---|---|---|
| **M1. Loop** | Workspace, `sheru-ai` with both adapters, `sheru-agent` | 1-4 | A script using `run_agent` completes a tool task on a local and a hosted model. The import and loop-size tests pass |
| **M2. Usable agent** | Core tools, permissions, basic chat, print and JSON modes, `doctor` | 5 | Sheru can make a small real change to its own repo. Fixed prompt is at most 1,500 tokens |
| **M3. Baseline** | Tier 1 tasks, Harbor adapter, first comparison with Pi (2a, then 2b if approved). Bridge chapters from chapter 5 to the packages, and a chapter on measuring | 6-10 | A report exists with success and tokens for both. After chapter 9, each package file maps to a chapter |
| **M4. Long work** | Context manager, sessions, skills, notes | 11-14 | A task larger than the context window finishes, and a killed session resumes |
| **M5. Setup and advisor** | First-run setup, sign-in and `auth.json`; a second model as an `advisor` tool ([10](10-setup-and-advisor.md)) | 15 | A new user reaches a working chat on a local server, OpenRouter, Anthropic and OpenAI without editing a file. Ablation 004a has run |
| **M6. Extension** | Subagents, MCP, ablations | 16-17 | Startup cost is the same with 5 or 100 MCP tools. Default settings follow ablation results |
| **M7. Proof** | Tuning, tier 2c, documentation | 18 | A parity report is published, whatever it shows |

**Records and outreach go with each milestone.** Every eval run adds a row to the [ledger](../../evals/ledger.md), and every feature that can be switched off gets an [ablation study](../../evals/ablations/README.md) with its token cost and effect on success. Posts and a video explain the work as it lands, with numbers taken only from those records ([plan](../outreach.md)): posts 1 and 2 after M3's chapters, post 3 and the video after the 2b report, post 4 at M6 and post 5 at M7.

**From M4 on, build first and measure in rounds** (decided 2026-12-26). Benchmarks take hours, so a milestone is built against offline tests with the scripted model and a quick check of a few tasks on a local model. Its tier 1 run, any paid run and the ablations of its switchable features then run together, once the milestone works. Chapters follow the working code. Each feature still gets a switch, so it can be measured later, and each study is written before its runs. The fairness rules do not change.

**Why measure at M3?** Before the optional features exist, a gap from Pi can only come from the prompt, the tools or the loop. Later it would be hard to tell what caused it.

M2 uses a simple output cap. Until M4 there is no compaction, so a full context ends the run with a clear error.

## Status

**M7: in progress.** [Tier 1b](../proposals/03-tier-1b.md), 37 harder Terminal-Bench tasks on the local model, is the tuning set.
- **Baseline** ([report](../../evals/reports/2026-12-28-tier1b-1b/summary.md)): Sheru 15 of 37, Pi 16 of 37. Sheru used 7.29 × Pi's tokens per solved attempt.
- **First fixes, 2026-12-29** ([report](../../evals/reports/2026-12-29-tier1b-fix1b/summary.md)): a cut-off reply no longer ends the run, sizes are calibrated by the server's count, cut output is saved, and a rule says to check work by running it.
  - Sheru 14 of 37, Pi 13 of 37. Sheru's uncached input halved.
  - Tokens per solved attempt are still 7.82 × Pi's, now because Sheru's failing runs go on to the turn limit while Pi's end at a cut-off.
  - Tier 1 still passes 16 of 16, at 0.73 × Pi's tokens.
  - The fixed prompt is now 545 tokens.
- **Turn limit, 2026-12-29** ([proposal 05](../proposals/05-stop-sooner-and-chat-tools.md)): 200 became 120.
  - Computed from the recorded runs: on the two tier 1b nights it would have saved 28% and 34% of tokens, without losing a solved task.
  - It cannot reach the 1.10 target alone. At 100 turns Sheru would still use about 4 × Pi's tokens per solved attempt, because Pi's failures end early on cut-off replies.
  - Whether the target should be measured on tasks both solve, or on uncached tokens, is left to the maintainer.
  - Measured on a tier 1b night at 120 ([report](../../evals/reports/2026-12-29-tier1b-t120/summary.md)): 26% fewer tokens, and no task lost to the limit. 12 solved, against 14 the night before, which is within one night's noise. 6.8 × Pi's tokens per solved attempt.
  - That night also found the bash tool keeping all output of a runaway command, 2.6 GB. It now keeps the end and saves at most 50 MB.
- **Thinking sent back, 2026-12-30** ([proposal 06](../proposals/06-send-thinking-back.md)): Sheru had dropped the model's thinking from the conversation, so Qwen stopped thinking after the first turn.
  - On tier 1b: 18 solved against Pi's 13 (interval +2.7 to +24.3 points), 3.2 × Pi's tokens per solved attempt, from 6.8. On tasks both solved, 1.23 ×.
  - Most of what is left is failed runs that reach the turn limit.
  - The same night with Pi, 2026-12-31 ([report](../../evals/reports/2026-12-31-tier1b-night/summary.md)): Sheru 16, Pi 18. Over both nights 34 against 31 of 74: level. Tokens per solved attempt 4.05 × Pi's.
- **Next:** the decision on the token target, then the full Terminal-Bench comparison, with several rounds so success can be told apart.

**M6: done** (2026-12-28): subagents (`task`, with `explore` and `worker`), MCP through one `mcp` tool with OAuth sign-in, and a `todo` tool, each off by default. [Chapter 16](../../chapters/16_subagents/README.md) and [chapter 17](../../chapters/17_mcp/README.md) are written.

- **Exit criterion 1, startup cost is the same with 5 or 100 MCP tools:** `test_the_prompt_and_tools_are_the_same_size_with_5_or_100_tools`. The `mcp` tool is 186 tokens a request whatever the servers hold; declaring 103 tools directly would be 6,280.
- **Exit criterion 2, defaults follow ablation results:** subagents off ([005](../../evals/ablations/005-subagents.md): called in 1 of 72 attempts), `todo` off ([006](../../evals/ablations/006-todo.md): no gain, and reminders made failing attempts 2 to 3 times longer), the advisor off ([004](../../evals/ablations/004-advisor.md)). MCP is off until a user names servers, as it needs them.
- **Against Pi on tier 1** ([report](../../evals/reports/2026-12-28-tier1-m6/summary.md)): Sheru 48 of 48, Pi 47 of 48, +2.1 points (+0.0 to +6.2). Tokens per solved attempt were **1.91 times Pi's, over the 1.10 target**, against 0.40 at M4. One attempt explains it: on `helper-bugs`, round 1, Qwen ran 100 bash commands and never used `edit`, for 2.13 million tokens, where its 15 earlier attempts on that task took 8 to 21 turns and at most 285,000. Without that attempt the ratio is 0.72. The run is reported as measured; the target is a mean, and a single long attempt can move it this far. [Proposal 03](../proposals/03-tier-1b.md) takes this up with a noise check.
- **A bug found by an eval:** `ContextManager.shorten` crashed when a long conversation had nothing to elide (005b); fixed in #9.

**M4: done** (2026-12-26). On `main` since 2026-12-26: the context manager (result caps, elision, summaries; `SHERU_SUMMARIES=0` turns summaries off), sessions (`-c`, `-r ID`, `sheru sessions`, `/tree`), skills with folder trust (`--no-skills`), and notes, off by default (`--notes`). Also `/compact`, `/context`, `/model`, messages typed while the agent works, and a project `.sheru/config.toml` under folder trust. Done since: chapters 11-14; `field-reports`, a task larger than the window, and a killed-session mode, `run_resume.sh`. Measured on 2026-12-26 at `1ef92ce`, on tier 1's 15 tasks × 3 rounds with qwen-local:

- **Against Pi** ([report](../../evals/reports/2026-12-26-tier1-m4/summary.md)): Sheru solved 45 of 45 and Pi 43 of 45, +4.4 points (95% interval +0.0 to +13.3), at 0.40 times Pi's tokens per solved attempt. Pi's two failures were on `field-reports`, where its summary of a full window hit the output limit.
- **Exit criterion 1, a task larger than the window finishes:** `field-reports`, 47,000 tokens of reports, was solved 3 of 3. Qwen searched the reports rather than reading them all, so the window never filled (largest request 17,030), and compaction was not exercised.
- **Exit criterion 2, a killed session resumes** ([report](../../evals/reports/2026-12-26-resume-m4/summary.md)): all 45 attempts were killed with SIGKILL after 3 tool calls and continued with `sheru -c`, and all 45 were solved. Resuming cost 1.59 times the tokens of an unbroken run, since the continued session sends its history again.
- **[Ablation 003](../../evals/ablations/003-summaries.md)**, summaries on and off: inconclusive, since no attempt filled the window.

Both criteria are met, but compaction has not yet been tested on a real task. That is left to [ablation 003b](../../evals/ablations/003-summaries.md#follow-up-003b-on-helper-bugs) on `helper-bugs`, added after round 1, in which context grows through 30 fixes. With it, tier 1 has 16 tasks.

**M5: done** (2026-12-27): `sheru setup`, `sheru auth`, OpenRouter sign-in, `auth.json`, and the advisor, with `/advisor`, `--advisor` and `SHERU_ADVISOR=0`. [Chapter 15](../../chapters/15_two_models/README.md) is written. Checked by hand on qwen-local on 2026-12-26: `sheru setup` found the server and passed its model check; a chat with a skill, `/context`, `/compact` and `/tree`; a run killed after 3 tool calls and continued with `-c`; and the advisor, with Qwen advising Qwen through a second provider, so the question was asked once. One real call to a Claude Haiku 5.5 advisor cost $0.00017. Later on 2026-12-27, `sheru setup` became `/setup` in a chat, which can change the advisor alone, and OpenRouter setup offers `~anthropic/claude-opus-latest` and `~openai/gpt-astra-latest`.

- **[Ablation 004a](../../evals/ablations/004-advisor.md)**, a Claude Haiku 5.5 advisor for qwen-local on tier 1: 48 of 48 with and without, so there was no room to help. Qwen called it in 4 of 48 attempts, always to check a plan after diagnosing the bug; $0.005 in all. The advisor stays off by default, and is worth measuring again only on tasks Qwen fails. The run also found that `LIMIT` could not see an advisor's cost with a local working model, now fixed.
- **[Ablation 003b](../../evals/ablations/003-summaries.md#results-of-003b)**: no attempt on `helper-bugs` filled the window. In 004a, three attempts did, and eliding old tool results was enough each time, so the summary step has still not run in an eval.
- **Permissions, changed after trying M5 by hand** (2026-12-27): the strict policy asked about nearly every command, and "always" covered only one exact command line. "Always" now covers a program inside the project, and the default is a new mode, `guarded`, which asks only before deleting, installing, the network, `sudo`, git that loses or publishes work, writes outside the project or to `.git/`, and reading secrets ([04](04-coding.md#permissions)). The strict policy stays as `permissions = "ask"`.

Planned [Spec 10](10-setup-and-advisor.md): first-run setup for a local server, OpenRouter, Anthropic and OpenAI; keys in `auth.json`, apart from the config; and an `advisor` tool, a capable second model that the working model calls for advice. The advisor was moved ahead of subagents, the M5 of the first plan, at your request: it needs a second provider in one session and usage counted per model, which subagents need too. Claude subscriptions are not offered, because Anthropic does not allow third-party products to offer claude.ai login without approval. ChatGPT and Codex subscriptions wait until OpenAI's terms allow them. Neither affects parity, which compares both harnesses on the same model reached with an API key. The advisor is the one hybrid approach M5 builds; routing and others come after it is measured. Built in its own worktree, after M4's round is written up and merged.

**M3: done** (2026-12-26). The baseline exists, both exit criteria are met, and its open questions are answered below. [Proposal 01](../proposals/01-after-m3-baseline.md), approved on 2026-12-25, set its order:

1. Image input in `read`, with spec changes to 01, 02, 03, 04, 06 and 07.
2. Three new tier 1 tasks: an image, and two that need more context than a 32K window.
3. A tier 1 run, then tier 2b on Claude Haiku 5.5, after you approve its spending limit. Done: 30 tasks chosen with seed 20261225 ([list](../../evals/tier2b-tasks.txt)), 3 rounds, approved with a $10 limit, raised to $15 to finish round 3.
4. M4. It starts with chapters 11 and 12 (context budget, compaction) if the new tier 1 tasks show that Sheru fails where Pi compacts and continues. These were chapters 6 and 7 when the proposal was written, and 10 and 11 before the chapter on measuring was added.

| Run | Sheru | Pi 1.12.0 | Tokens per solved attempt | Report |
|---|---|---|---|---|
| Tier 1, `qwen-local`, 10 tasks × 3 | 30 / 30 | 30 / 30 | Sheru 0.58 × Pi | [tier1-qwen2](../../evals/reports/2026-12-25-tier1-qwen2/summary.md) |
| Tier 2a, Haiku 5.5, 8 tasks × 1 | 6 / 8 | 6 / 8 | Sheru 0.71 × Pi | [2a-haiku](../../evals/reports/2026-12-25-2a-haiku/summary.md) |
| Tier 1, `qwen-local` with images, 13 tasks × 3 | 39 / 39 | 38 / 39 | Sheru 0.67 × Pi | [tier1-qwen3](../../evals/reports/2026-12-25-tier1-qwen3/summary.md) |
| Tier 2b, Haiku 5.5, 29 tasks × 3 | 67 / 87 | 63 / 87 | Sheru 0.62 × Pi | [2b-haiku](../../evals/reports/2026-12-26-2b-haiku/summary.md) |

The one gap with a clear cause in 2a was image input. Steps 1 and 2 are done:

- **Images:** `read` returns images, and chat attaches dropped files and `/paste`. Both harnesses solved `screenshot-error` 3 of 3.
- **Pi's one tier 1 failure** came from an unclear task instruction, since fixed.
- **Compaction stays in M4, but the question is not settled.** The two long-context tasks did not fill the window. The models pulled out the parts they needed with `awk` and `sed`, and Sheru's largest request was about 17,000 of 32,768 tokens. So the tasks show that a model with shell tools can often avoid a full window. They do not show what Sheru does when it cannot. M4 needs a task that cannot be cut down that way, such as reports with no common structure, before chapter 11 is written.

**What 2b shows.** Sheru 77.0%, Pi 72.4%: +4.6 points, with a 95% interval of -3.4 to +12.6, and 0.62 times Pi's tokens per solved attempt. It is the first run large enough for the interval to exclude Sheru being 5 points behind. It is not a parity claim, which waits for tier 2c. One task, `torch-pipeline-parallelism`, is excluded for both: its test ran out of time under emulation twice, for both harnesses. The failures, read from the transcripts:

- **Background processes are killed.** Sheru's `bash` kills a command's process group when the command ends, so `slow-job &` dies at once. On `query-optimize`, where Pi passed 3 of 3 and Sheru 1 of 3, this turned the model's check of its own answer into waiting until the task ran out of time. Sheru started background processes in 8 of the 30 tasks. Pi keeps them until a timeout or the end of the run. This is [ablation 002](../../evals/ablations/002-background-processes.md), to be measured on tasks other than 2b's (fairness rule 5).
- **Running out of time** was the most common failure for both: Sheru 11 attempts, Pi 10, mostly on long builds and computations (`make-doom-for-mips`, `compile-compcert`, `install-windows-3.11`, `protein-assembly`).
- **Context did not limit either harness.** No log of either shows a context error. Sheru's largest request was 183,481 tokens, on `path-tracing-reverse`, which it passed 3 of 3, against Haiku's window of 1,000,000. So 2b says nothing about compaction, as [proposal 01](../proposals/01-after-m3-baseline.md) expected.

**Bridge chapters 6 to 9** were added during M3, after a reader found the packages hard to follow from chapter 5: they use Pydantic, streaming and `async` in ways no chapter had shown. The new chapters cover typed messages, streaming from real servers, async, and model profiles, and the planned chapters moved from 6-12 to 10-16. Chapter 10, on measuring an agent, followed at the user's request, so they are now 11-17. It explains benchmarks, builds a small bench with hidden tests and a bootstrap interval, and shows how Sheru's evals are run. Chapter 2 now introduces Pydantic from the start, and [`docs/codebase.md`](../codebase.md) maps the packages to the chapters, with recipes for adding a tool, a hook, a provider setting and a doctor check. Each new chapter ran once on `qwen-local`: it wrote and read back a file, and saved the conversation. Chapter 9's `check` passed all three checks there.

Total spend so far: about $5.1 as reported: $5.00 for 2b's counted attempts, plus the excluded `torch-pipeline-parallelism` attempts, $0.11 for 2a, and about $0.001 of live checks.

**M2: done.** `sheru-coding` and `sheru-cli` exist, with chapter 5. All offline tests pass.

- **Real change to its own repo.** On a fresh clone, `sheru --json -p` with `qwen-local` added `sheru --version` and a test for it, in 10 turns. Its patch passed the tests and lint unchanged, and is commit `c734ee2`. Print mode denied every attempt to run tests, as it should, so they were run afterwards.
- **Fixed prompt.** The system prompt and four core tools are 510 tokens (159 prompt, 351 tools), checked by `test_agent.py` against the 1,500 limit.
- **`sheru doctor` on `qwen-local`:** endpoint, plain request, 5 of 5 tool calls and a 20,536-token context all pass. 1,024 tokens were served from the prompt cache.

**Left for later milestones**, although specs 04 and 06 describe them:

| Missing | Arrives with |
|---|---|
| Sessions, `--resume`, `sheru sessions`, `/tree` | M4 |
| Compaction, `/compact`, `/context`; elision instead of the plain output cap | M4 |
| Project `.sheru/config.toml` and folder trust | M4 |
| Skills and notes, with their `--no-*` options | M4 |
| `/model`, and messages typed while the agent works | M4 |
| First-run setup, sign-in, `auth.json`, the advisor | M5 |
| Subagents (`task`, with `explore` and `worker`) and MCP (`mcp`, `sheru mcp list`): built 2026-12-27; subagents are off by default, as [ablation 005](../../evals/ablations/005-subagents.md) decided: Qwen called `task` in 1 of 72 attempts. Chapters 16 and 17 written. A `todo` tool, off as [ablation 006](../../evals/ablations/006-todo.md) decided. Next: 005c (a prompt line for subagents), custom agent types | M6 |
| Streamed Markdown. Answers stream as plain text for now | When it is needed |

**Choices made while building M2:**

- `doctor` skips the context check for paid providers, because filling a large window costs real money.
- An OpenAI-compatible provider counts as paid only if its configuration says `paid = true`. Paid providers show costs, and `doctor` asks before using them.
- A bare model name, or `SHERU_MODEL`, refers to the `local` provider at `SHERU_BASE_URL`, which defaults to Ollama. That matches the chapters.
- When nothing can approve (print and JSON modes), the denial tells the model not to retry in another form. On the self-change task this cut 19 turns to 10, and denied attempts from 9 to 3.

### M1

| Date | Model | Server | Result |
|---|---|---|---|
| 2026-12-25 | `qwen-local` (Qwen4-35B-A3B, UD-Q4_K_M GGUF) | OpenAI-compatible at `127.0.0.1:8000/v1` | 3 of 3 passed, about 1.4 s and 90 output tokens each |
| 2026-12-25 | `claude-haiku-5-5` | Anthropic API | 1 of 1 passed, 2.0 s, 1,157 new + 565 cached tokens in, 142 out |

`--server` and `OpenAICompatProvider` take either the base URL (`.../v1`) or the full endpoint (`.../v1/chat/completions`).

**Still to do by hand:** each chapter's "Try it" prompts once. Chapters read `SHERU_BASE_URL` and `SHERU_MODEL` from the environment, not command-line flags.

## Open questions

| Question | Settled in |
|---|---|
| Which local model is reliable enough at tool calls on 24 GB? | M2, with `doctor`. `qwen-local` (Qwen4-35B-A3B, UD-Q4_K_M) passes. Its memory size has not been checked against 24 GB |
| Which hosted model for tier 2? Cheaper models allow more attempts | Claude Haiku 5.5, chosen before M3 |
| Do benchmark images run acceptably on an ARM Mac? | M3, with 2a. Yes, under emulation: the 10 tasks took about 20 minutes, with both harnesses running at once. Two QEMU tasks failed setup for both, because a Debian mirror returned 404s |
| Is one replacement per `edit` call enough, or are several better? | M3: enough, decided 2026-12-26 from transcripts. Pi's `edit` takes a list, `edits[]`: in 2b its 30 calls carried 76 replacements. Sheru's models send several `edit` calls in one reply instead: Haiku's 19 replies with edits carried 29, and Qwen's 120 in 198 tier 1 attempts carried up to 20 each. A list would save no turns. Only 8 times in those 198 did Qwen follow one edit with another to the same file a turn later. Sheru's 2 failed edits in 2b were both its stale-file check, after a `bash` script had rewritten the file: the check doing its job |
| Should `task` be on by default? | M6 |
| May Sheru sign in with a ChatGPT or Codex subscription? Only if OpenAI's terms allow third-party tools to | M5: not until they do |
| Other hybrid approaches, such as routing hard turns to the capable model | After the advisor is measured on tasks Qwen fails |
| How do people install Sheru without a clone? [Proposal 02](../proposals/02-installable-sheru.md): release wheels, an install script, then PyPI | Phase 1, from git, built 2026-12-27 on `feat/distribution`; releases and PyPI later |
| Is the advisor worth its cost for a local working model? | M5, ablation 004a: not answered. Qwen solved all of tier 1 without it, so it had nothing to add; it cost $0.0001 per solved attempt. To measure again on tasks Qwen fails |
| Should `after_tool` hooks run when a tool raises an exception? Found while writing [the tour](../codebase.md) | M4: yes, decided 2026-12-26. Every result passes through them, so a log or the context budget misses nothing |

## Your review

These choices are the most expensive to change later:

1. Four packages, with features attached by hooks ([01](01-architecture.md))
2. The message types and tool protocol ([02](02-ai.md), [03](03-agent.md))
3. One fixed `mcp` tool instead of declaring each tool ([05](05-subagents-and-mcp.md))
4. Standalone chapters that repeat code ([07](07-chapters.md))
5. Parity defined as same model, within 5 points of Pi ([08](08-evals.md))
