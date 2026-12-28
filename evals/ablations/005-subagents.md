# 005. Subagents: the `task` tool

**Status:** run, decided. **Date:** written 2026-12-27, before any run; run 2026-12-28.

## Question

With the `task` tool ([spec 05](../../docs/specs/05-subagents-and-mcp.md#subagents)), the model can hand part of the work to a fresh agent with an empty conversation: `explore` only reads, `worker` can also change files. The parent's conversation gains one answer per task, however much the child read. Does that raise the share of tasks a local model solves, or lower the total tokens per solved attempt, children included, enough to turn it on by default?

The trade is not obvious. A child saves the parent from carrying what it read, but it pays its own fixed prompt on every request, and the parent pays 183 tokens a request for having the tool. On a task where the parent would have read only a few files, a task costs more than doing the work itself.

## Setup

- **Switch:** `SHERU_SUBAGENTS=0` (off) against `1` (on). Off has no `task` tool, so its requests are those of a normal run; the system prompt is the same either way.
- **Fixed tokens:** 183 more per parent request with the tool on, for its definition (`o200k_base`). A child pays its own prompt and tools on each of its requests.
- **Counting:** a run's total includes its children's tokens (spec 05), and `subagents` in each attempt's metadata gives them apart, with the number of tasks.
- **Commit:** the one that adds this study on `feat/ablation-005` (main's `a093fb1` and this file); both settings run it.
- **005a, tier 1:** `qwen-local`, all 16 tasks × 3 rounds per setting, off and on interleaved by round:

      evals/run_ablation.sh 005a SHERU_SUBAGENTS 3

- **005b, room to improve:** `qwen-local` on the 8 tasks of 2a's Terminal-Bench sample, 3 rounds per setting, interleaved, as in [006b](006-todo.md):

      DATASET=terminal-bench-sample@2.0 evals/run_ablation.sh 005b SHERU_SUBAGENTS 3

  If 006b finds that `qwen-local` solves all 24 attempts there without help, 005b is not run, and that is the reason given here.
- **Cost:** none. Both parts run on the local model.

## Reported

- Success with and without, with its 95% interval, and total tokens per solved attempt, children included, for 005a and 005b apart.
- **How often the model used it:** attempts with at least one task, tasks per attempt, explore against worker, and the children's share of the tokens.
- From the transcripts: what the model handed off (a search, a change, the whole task), whether the prompt it wrote gave the child enough to work with, whether the child's answer was used, and every task whose result changed, with why.

## Decision rule

Decided before the runs:

- **On by default** if, in 005a and 005b together, success stays within -5 points at the 95% interval's lower end, and total tokens per solved attempt, children included, fall by 10% or more. Or if success rises in 005b with the interval's lower end above -5 points, and total tokens per solved attempt rise by at most 10%.
- **Off by default** otherwise, and in any case if the model calls `task` in fewer than 10% of attempts: an unused tool costs 183 tokens a request and cannot help.
- **If it is rarely used,** the next step is a prompt line saying when a task is worth it, measured as 005c with this same rule and written up here before it runs.

## Results

Both parts ran Sheru `e37f8f8` (main's `a093fb1` and this file) on `qwen-local`, off and on interleaved by round. 005b's report says `e37f8f8-dirty` only because 005a's report folder was in the working tree. 005b ran because 006b found `qwen-local` solving 46% of those attempts with no help.

| | 005a on | 005a off | 005b on | 005b off |
|---|---|---|---|---|
| Tasks × attempts | 16 × 3 | 16 × 3 | 8 × 3 | 8 × 3 |
| Success | 100.0% | 100.0% | 50.0% | 41.7% |
| Difference (95% interval) | +0.0 (+0.0 to +0.0) | | +8.3 (+0.0 to +20.8) | |
| Tokens per solved attempt | 24,236 | 29,976 | 459,715 | 1,041,753 |
| Ratio | 0.81× | | 0.44× | |
| Attempts that called `task` | 1 of 48 | | 0 of 24 | |

Reports: [005a](../reports/2026-12-28-ablation-005a/summary.md), [005b](../reports/2026-12-28-ablation-005b/summary.md). As in 006b, `qemu-startup` and `qemu-alpine-ssh` are left out: Harbor's `apt-get install` got 404s from deb.debian.org in all 12 of their attempts, before Sheru started.

## What changed in the transcripts

- **The model almost never used the tool.** One `task` call in 72 attempts: an `explore` child in one `failing-test` attempt, 14,336 tokens, solved. No `worker` was ever started, and no task was started on any Terminal-Bench task, the long ones where a fresh context could have helped.
- **So every difference above is noise.** In 005b both settings behaved the same except for the 183 tokens of the tool's definition, yet success differed by +8.3 points (`chess-best-move` 1 of 3 against 0 of 3, `configure-git-webserver` 2 of 3 against 1 of 3) and tokens per solved attempt by 0.44 times. This is the best measure yet of how much these 8 tasks at 3 rounds move by chance: a token ratio of 2 either way, and 8 points, can come from nothing. 005a's 0.81× is the same.
- **One crash was a Sheru bug, not the tool's:** one `regex-log` attempt with the tool on ended with `UnboundLocalError` in `ContextManager.shorten`. When the conversation was over its limit but no old tool result could be elided, a variable was used before it was set. `regex-log` failed every other attempt in both settings, so the result is unchanged. Fixed separately.

## Decision

**Off by default.** The rule's floor decides it: the model called `task` in 1.4% of attempts, under 10%, and an unused tool cannot help. The success and token differences do not count for it, since the tool was not used where they arose.

The next step, as the rule says, is 005c: one prompt line saying when a task is worth it (for example, reading many files to answer one question), measured with this same rule and written up here before it runs.
