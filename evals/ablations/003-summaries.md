# 003. Summaries when the context is full

**Status:** 003 and 003b run, both inconclusive: in neither did a conversation fill the window, so the two settings ran the same code. Elision has now run on real tasks (in ablation 004a) and was always enough; no summary has been made in any eval. **Date:** 2026-12-26, 003b 2026-12-27.

## Question

When a conversation would not fit, Sheru first replaces old tool results with one line each, and only if it is still above 60% of the usable window does it ask the model for a summary of the older part ([`context.py`](../../packages/sheru-coding/src/sheru_coding/context.py), spec 04). Does the summary step help, compared with eliding alone?

Eliding alone forgets what the old results said; a summary keeps what the model found in them, but costs a request and can lose detail. A task that reads more than the window holds is where this matters: [`field-reports`](../local/field-reports), new in M4, has 40 reports of about 47,000 tokens in all, against qwen-local's 32,768. On tasks that fit, neither step runs, so both settings should match.

Summaries stay on by default if success with them is not lower, and their cost is small.

## Setup

- **Switch:** `SHERU_SUMMARIES=0` turns the summary step off; elision and result caps stay. Passed to Harbor with `--ae`. On by default. Fixed tokens are the same, 509.
- **Commit:** the one commit both settings run, after M4's features were merged.
- **Tasks and model:** tier 1 on `qwen-local`, the 15 tasks × 3 rounds, off and on interleaved by round with [`run_ablation.sh`](../run_ablation.sh). The tasks are tier 1's, chosen before this study; `field-reports` was written for M4's exit criterion, not tuned against this switch.
- **Decision rule:** summaries stay on if the success interval is above -5 points and tokens per solved attempt rise by at most 10%. Because only `field-reports` (and any task that overflows) can differ, its 3 + 3 attempts are also reported on their own; with so few, they show a direction, not a verdict.

## Follow-up: 003b, on `helper-bugs`

Planned on 2026-12-26, before any run of it, after round 1 of this study's tier 1 run showed that `field-reports` does not fill the window: Qwen read five reports, saw that their sentences repeat, and found the rest with `grep`. Its largest request was 12,893 tokens. If no task overflows, this study can only show that both settings match.

[`helper-bugs`](../local/helper-bugs) is built so that searching does not help: 30 modules of 12 small functions, about 25,000 tokens, each with one function that does not do what its docstring says, and a test suite that fails on those 30. The task is to make the suite pass. Each fix needs that function read and edited and the tests run again, so the conversation grows through the work, the way long tasks grow, rather than through one large read. The hidden tests also check every function with other inputs, so code special-cased to the visible tests fails. Checked: the oracle scores 1, an agent that does nothing scores 0.

- **Runs:** `ONLY=helper-bugs evals/run_ablation.sh 003b SHERU_SUMMARIES 5`: 5 attempts with summaries off and 5 on, interleaved, on the same commit as above plus this task.
- **Reported:** success; tokens per solved attempt; and from the transcripts, how often the window filled, how many summaries were made, and whether the model redid work it had already done after an elision or a summary.
- **Decision rule:** as above. With 5 + 5 attempts on one task, a difference shows a direction, not a verdict; the transcripts carry more weight than the rate.

## Results

Run on 2026-12-26 at `1ef92ce` (the report says `-dirty` only because the tier 1 report, written earlier in the same round, was an untracked folder), 15 tasks × 3 rounds per setting, interleaved. Report: [`2026-12-26-ablation-003`](../reports/2026-12-26-ablation-003/summary.md).

| | Summaries on | Summaries off |
|---|---|---|
| Success | 45 of 45 | 45 of 45 |
| Tokens per solved attempt | 18,484 | 22,598 |
| Mean turns | 5.7 | 6.1 |
| Mean agent time | 28.3 s | 28.9 s |
| `field-reports` | 3 of 3 | 3 of 3 |
| Largest request on `field-reports` | 13,417 to 19,120 tokens | 16,844 to 19,476 tokens |

## What changed in the transcripts

Nothing that the switch could cause. Sheru shortens a conversation only when the next request would not fit the usable window, about 24,500 of qwen-local's 32,768 tokens, and the largest request in all 90 attempts was 19,476. No attempt elided a result or made a summary: no transcript has a context notice or a summary header. Both settings ran the same code.

So the difference in tokens, 0.82 times, is the variation between two runs of one setup. It is worth keeping: on tier 1 with Qwen, tokens per solved attempt can differ by about 20% with nothing changed, so a smaller difference from a switch says little without more rounds.

On `field-reports`, Qwen read a few reports and then searched the rest, in every attempt of this study and of the M4 tier 1 run. Pi, on the same model, read the reports one by one, filled the window and compacted. In 2 of its 3 attempts the summary hit its output limit and failed ("Summarization failed: generation hit the token cap and the summary is incomplete"), and the run ended without writing `findings.csv`. That is the failure summaries are meant to prevent, seen in the other harness: a summary of a full window must fit in its reply limit.

## Results of 003b

Run on 2026-12-26 to 27 at `d67958c`, `helper-bugs` only, 5 attempts per setting, interleaved. Report: [`2026-12-27-ablation-003b`](../reports/2026-12-27-ablation-003b/summary.md).

| | Summaries on | Summaries off |
|---|---|---|
| Success | 5 of 5 | 5 of 5 |
| Tokens per solved attempt | 148,676 | 132,998 |
| Mean turns | 13.2 | 13.2 |
| Mean agent time | 85.4 s | 73.0 s |
| Largest request | 16,842 to 20,600 tokens | 15,168 to 19,745 tokens |

Again no attempt shortened its conversation: no context notice in any of the 10 transcripts. Qwen fixed the 30 functions in batches, often several edits in one turn, and ran the tests a few times rather than after every fix, so the conversation stayed under the usable window of about 24,500 tokens. The 1.12× difference in tokens is within the noise 003 measured.

### Elision, seen in ablation 004a

The same task did fill the window in [ablation 004a](004-advisor.md), on the same commit, with summaries on: in 2 of the 3 `helper-bugs` attempts with the advisor tool, and 1 of the 3 `field-reports` attempts. In those three attempts Sheru elided old tool results 4 times (for example "about 30,659 → 14,782 tokens"). Each time eliding alone brought the conversation under 60% of the window, so no summary was asked for, and all three attempts were solved. Those attempts took 20 to 39 requests against 10 to 22 in the others, which is where they came to fill the window.

So on qwen-local's window, the first step does the work, and the summary step has still never run in an eval.

## Decision

From 003b: summaries stay on, the default, unmeasured. Two runs built to reach the window did not reach it, and the case where a summary matters (eliding is not enough) has not appeared. Measuring it needs a task whose tool results stay needed, or a smaller window, such as `qwen-local` set to 16,384 tokens; that is a new study, not a third repeat of this one.

No decision from 003: summaries stay on, the default, because nothing here argues either way. [003b](#follow-up-003b-on-helper-bugs), on `helper-bugs`, is the run that can decide it.
