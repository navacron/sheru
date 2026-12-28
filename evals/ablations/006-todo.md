# 006. A todo tool: a plan the model keeps

**Status:** run, decided. **Date:** written 2026-12-27, before any run; run 2026-12-27 to 28.

## Question

With a `todo` tool, the model can keep a checklist for work with several steps: it sends the whole list each time, with at most one step in progress, and Sheru repeats the list into a tool result after six other tool calls without an update, so the plan stays near the end of the context ([`todo.py`](../../packages/sheru-coding/src/sheru_coding/todo.py)). Does that raise the share of tasks a local model solves, or cut its tokens per solved attempt, enough to turn it on by default?

Opinions differ, and none of them is a measurement on a local model in this harness:

- **Pi leaves it out on purpose.** Its author writes that to-do lists "generally confuse models more than they help", because they add state the model must keep right, and suggests a `TODO.md` file instead ([post](https://www.mariozechner.at/posts/2025-11-30-pi-coding-agent/)). He gives no measurement.
- **Claude Code, Codex and Manus keep one,** Manus by rewriting a `todo.md` so that the plan stays in the model's recent attention on tasks of about 50 tool calls.
- **One study measured it** ([arXiv 2609.20804](https://arxiv.org/abs/2609.20804), September 2026): an `update_plan` tool with the plan re-sent each turn, on SWE-Bench Verified. A 30B model went from 13.6% to 25.2% solved, at about 4.5 times the cost. For 120B and larger models, success changed by -0.4 to -2.6 points (not significant), and cost changed by +36% for one and about -30% for two.

`qwen-local` (Qwen4 35B, 3B active parameters) is closest to the study's weak model in size, but solves every tier 1 task already. So this study has two parts: tier 1, to measure the cost and any harm, and a harder set, to see whether there is a gain where there is room for one.

## Setup

- **Switch:** `SHERU_TODO=0` (off) against `1` (on). Off has no `todo` tool and no reminders, so its requests are those of a normal run. Nothing else differs: no prompt line is added.
- **Fixed tokens:** 123 more per request with the tool on, for its definition (`o200k_base`). The reminder adds the list's text to one tool result in seven, only while the plan has unfinished steps.
- **Commit:** the one that merges this study; both settings run it.
- **006a, tier 1:** `qwen-local`, all 16 tasks × 3 rounds per setting, off and on interleaved by round:

      evals/run_ablation.sh 006a SHERU_TODO 3

- **006b, room to improve:** `qwen-local` on the 8 tasks of 2a's Terminal-Bench sample (`terminal-bench-sample@2.0`), where Claude Haiku 5.5 solved 6 of 8 and `qwen-local` has not run, 3 rounds per setting, interleaved:

      DATASET=terminal-bench-sample@2.0 evals/run_ablation.sh 006b SHERU_TODO 3

  If `qwen-local` solves all 24 attempts with the tool off, 006b cannot show a gain, and that is reported as the result. These tasks are not used for tuning: 2b's sample is untouched (fairness rule 5).
- **Cost:** none. Both parts run on the local model. 006a is about 96 attempts and a few hours; 006b's tasks are longer.

## Reported

- Success with and without, with its 95% interval, and tokens per solved attempt, for 006a and 006b apart.
- **How often the model used it:** attempts with at least one `todo` call, updates per attempt, and reminders (from each attempt's `todo` metadata).
- From the transcripts: when the model planned (at the start, after reading, never), whether it kept the list current, whether a reminder was followed by an update or a change of course, and every task whose result changed, with why.

A first check by hand, before this study, already shows the main risk: on a local copy of `helper-bugs`, `qwen-local` with the tool on never called it, and fixed all 30 bugs in 12 turns. Asked to plan with it, on a small task, it used it correctly: a list of 4 steps, one in progress, all marked done.

## Decision rule

Decided before the runs:

- **On by default** if, in 006b, success rises with the 95% interval's lower end above -5 points, and tokens per solved attempt rise by at most 10%. Or if, in 006a and 006b together, success stays within that interval and tokens per solved attempt fall by 10% or more.
- **Off by default** otherwise, and in any case if the model calls `todo` in fewer than 10% of attempts: an unused tool cannot help, and costs 123 tokens a request.
- **If it is rarely used,** the next step is one prompt line asking for a plan on work with several steps, measured as 006c with this same rule and written up here before it runs. Not a different conclusion from these runs.

## Results

Both parts ran Sheru `a093fb1` on `qwen-local`, off and on interleaved by round. 006b's report says `a093fb1-dirty` only because 006a's report folder was in the working tree; no code changed between the parts.

| | 006a on | 006a off | 006b on | 006b off |
|---|---|---|---|---|
| Tasks × attempts | 16 × 3 | 16 × 3 | 8 × 3 | 8 × 3 |
| Success | 100.0% | 100.0% | 54.2% | 45.8% |
| Difference (95% interval) | +0.0 (+0.0 to +0.0) | | +8.3 (-8.3 to +29.2) | |
| Tokens per solved attempt | 53,073 | 36,116 | 944,498 | 418,057 |
| Ratio | 1.47× | | 2.26× | |
| Mean turns | 7.6 | 7.0 | 34.5 | 23.9 |
| Attempts that called `todo` | 2 of 48 | | 7 of 24 | |
| Updates / reminders | 4 / 9 | | 20 / 96 | |

Reports: [006a](../reports/2026-12-27-ablation-006a/summary.md), [006b](../reports/2026-12-28-ablation-006b/summary.md).

- **006b's tasks:** the dataset has 10 tasks. `qemu-startup` and `qemu-alpine-ssh` failed in all 12 of their attempts, with the tool on and off, because Harbor's `apt-get install` got 404s from deb.debian.org before Sheru started; 2a left them out for the same reason. They are excluded, which leaves the study's 8 tasks. With them in, the difference is +6.7 (-6.7 to +23.3). Tokens include the 4 attempts at `chess-best-move` that hit Harbor's time limit (1 on, 3 off): Harbor records no usage for those, so the report adds up each finished request from Sheru's own log.
- **Usage:** 9 of 72 attempts called `todo` (12.5%), above the rule's 10% floor. In 006a, only `helper-bugs`, 2 of 3 attempts. In 006b, every attempt at `build-cython-ext` and `configure-git-webserver`, and one at `polyglot-c-py`.

## What changed in the transcripts

- **Three tasks changed result, and two of the changes had nothing to do with the tool.** `chess-best-move` went from 0 of 3 to 2 of 3, and `regex-log` from 1 of 3 to 0 of 3, in attempts that never called `todo`: the only difference there was 123 tokens of definition, so these are run-to-run noise (off timed out 3 times on chess, on once). The one change in attempts that used it: `configure-git-webserver`, 1 of 3 to 2 of 3.
- **Qwen planned at the start and then left the plan alone.** In all 9 attempts the first `todo` call came within the first 4 tool calls. After that it updated rarely, often only at the very end, to mark every step done: `build-cython-ext` marked 6 of 6 done in all three attempts and failed all three.
- **The reminders were mostly ignored, and kept failing attempts going.** Across 006b there were 96 reminders and 13 updates after the first plan. On the failing tasks, attempts with the tool ran 2 to 3 times as long: `build-cython-ext` made 160, 130 and 77 tool calls against 63, 57 and 49 without it, and one `polyglot-c-py` attempt made 202 calls with 33 reminders and no update after call 9. That, not the 123 tokens, is where 006b's token rise came from. How large the rise is, is less certain: in [005b](005-subagents.md#what-changed-in-the-transcripts), on the same tasks, two settings that behaved the same differed by 0.44 times in tokens, so a ratio near 2 can arise by chance. The longer failing attempts are the evidence here, not the ratio.
- **006a's token rise was noise.** 979,000 of the extra tokens came from `field-reports`, where `todo` was never called; a run-to-run swing, like the 18% seen in 003 with nothing changed.

## Decision

**Off by default.** Neither condition for turning it on was met. 006b's interval goes down to -8.3 points, and tokens per solved attempt rose 2.26 times there (1.47 times in 006a, though that was noise). The tool was used in 12.5% of attempts, so the "rarely used" step (006c, a prompt line) does not apply.

The tool stays, off, for anyone who wants it with `--todo`. A follow-up worth measuring before trying again: a reminder that stops after one or two unanswered repeats, since repeating an unchanged plan into long failing attempts was the main cost.
