# 004. An advisor for the working model

**Status:** planned; needs your approval of a spending limit. **Date:** 2026-12-26.

## Question

With an `advisor` tool ([spec 10](../../docs/specs/10-setup-and-advisor.md#the-advisor)), the working model can send the conversation so far to a stronger model and get advice back, at most three times per message. Does that raise the share of tasks a local model solves, and at what cost?

Anthropic reports gains for its own version, for Haiku advised by Opus on coding tasks, and expects most of the value from an early call and a final check. Sheru's version runs in the client and pairs any two models, so the question here is different: does a small local model call the advisor at sensible times, follow the advice, and solve more?

## Setup

- **Switch:** `SHERU_ADVISOR=0` (off) against `1` (on), both with `SHERU_ADVISOR_MODEL` set and `SHERU_ADVISOR_CONFIRM=0`, since no one can confirm in a container. Off has no advisor tool and no prompt lines, so its requests are those of a normal run.
- **Fixed tokens:** 138 more per request with the advisor on: 70 for the prompt lines and 68 for the tool definition (`o200k_base`).
- **Working model:** `qwen-local`, tier 1, all 16 tasks × 3 rounds, off and on interleaved by round with [`run_ablation.sh`](../run_ablation.sh).
- **Advisor:** first `anthropic/claude-haiku-5-5`, because it is cheap. If it helps, or the transcripts show the advice was good but too little, a second run uses `anthropic/claude-sonnet-5-5`, written up here as 004a-2 before it runs.
- **Command:** with the key loaded from `~/.config/sheru/secrets.env` (never printed):

      set -a; . ~/.config/sheru/secrets.env; set +a
      ADVISOR=anthropic/claude-haiku-5-5 LIMIT=1 evals/run_ablation.sh 004a SHERU_ADVISOR 3

## Cost

Only advisor calls cost money; the working model is local. A call sends the transcript, at most the size of Qwen's usable window, about 25,000 tokens, and gets back at most 1,500.

| Advisor | Expected, 48 attempts with it | Worst case: 3 full calls in every attempt |
|---|---|---|
| Claude Haiku 5.5 ($0.10 in, $0.50 out per million) | about $0.10 | about $0.50 |
| Claude Sonnet 5.5 ($2 in, $10 out per million) | about $2 | about $9.50 |

"Expected" assumes two calls per attempt with 8,000-token transcripts, about what tier 1 conversations reach. `LIMIT` stops the runner before a run that could pass it, counting reported costs doubled. About $4.89 of the $15 credit is left, cautiously, after 2b.

## Reported

- Success with and without, with its 95% interval, and tokens of the working model per solved attempt.
- Advisor calls per attempt, advisor tokens and the total cost per solved attempt.
- From the transcripts: when the model called the advisor (before work, when stuck, before finishing, or never), whether it followed the advice, and every task whose result changed, with why.

## Decision rule

Decided before the runs: the advisor is recommended for local models if success rises and the interval's lower end is above -5 points, at an advisor cost the [README](../../README.md) states per solved task. It stays off by default either way, since it needs a second provider and sends the conversation there. If Qwen rarely calls it, that is the finding, and the next step is the prompt lines, measured again, not a different conclusion.

## Results

## What changed in the transcripts

## Decision
