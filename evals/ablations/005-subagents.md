# 005. Subagents: the `task` tool

**Status:** planned, not run. **Date:** written 2026-12-27, before any run.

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

Not run yet.

## What changed in the transcripts

## Decision
