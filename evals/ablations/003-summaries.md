# 003. Summaries when the context is full

**Status:** planned. **Date:** 2026-12-26.

## Question

When a conversation would not fit, Sheru first replaces old tool results with one line each, and only if it is still above 60% of the usable window does it ask the model for a summary of the older part ([`context.py`](../../packages/sheru-coding/src/sheru_coding/context.py), spec 04). Does the summary step help, compared with eliding alone?

Eliding alone forgets what the old results said; a summary keeps what the model found in them, but costs a request and can lose detail. A task that reads more than the window holds is where this matters: [`field-reports`](../local/field-reports), new in M4, has 40 reports of about 47,000 tokens in all, against qwen-local's 32,768. On tasks that fit, neither step runs, so both settings should match.

Summaries stay on by default if success with them is not lower, and their cost is small.

## Setup

- **Switch:** `SHERU_SUMMARIES=0` turns the summary step off; elision and result caps stay. Passed to Harbor with `--ae`. On by default. Fixed tokens are the same, 509.
- **Commit:** the one commit both settings run, after M4's features were merged.
- **Tasks and model:** tier 1 on `qwen-local`, the 15 tasks × 3 rounds, off and on interleaved by round with [`run_ablation.sh`](../run_ablation.sh). The tasks are tier 1's, chosen before this study; `field-reports` was written for M4's exit criterion, not tuned against this switch.
- **Decision rule:** summaries stay on if the success interval is above -5 points and tokens per solved attempt rise by at most 10%. Because only `field-reports` (and any task that overflows) can differ, its 3 + 3 attempts are also reported on their own; with so few, they show a direction, not a verdict.

## Results

## What changed in the transcripts

## Decision
