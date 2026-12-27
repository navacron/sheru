# 004. An advisor for the working model

**Status:** 004a run with Claude Haiku 5.5: no change in success (48 of 48 both ways, so no room to rise), 4 advisor calls in 48 attempts, $0.005 in all. 004a-2 (Sonnet) not run. **Date:** planned 2026-12-26, run 2026-12-27.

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

Run on 2026-12-27 at `d67958c` (the report says `-dirty` only because 003b's report, written just before, was an untracked folder), 16 tasks × 3 rounds per setting, interleaved, with a $1 limit. The ledger shows its cost as "local" because only the working model's cost goes there; the advisor's is below. Report: [`2026-12-27-ablation-004a`](../reports/2026-12-27-ablation-004a/summary.md).

| | Advisor on | Advisor off |
|---|---|---|
| Success | 48 of 48 | 48 of 48 |
| Tokens per solved attempt (working model) | 54,558 | 30,550 |
| The same without `helper-bugs` | 24,330 | 24,234 |
| Mean turns | 7.6 | 6.7 |
| Mean agent time | 45.6 s | 32.6 s |
| Attempts that called the advisor | 4 of 48 | none (no tool) |
| Advisor tokens | 23,688 written to cache, 16 uncached, 3,817 out | |
| Advisor cost | $0.0049 in all, $0.0001 per solved attempt | |

Success cannot rise: Qwen solves every tier 1 task without help, so the interval is +0.0 to +0.0. The token difference is all `helper-bugs`: 276,442 to 657,995 tokens with the tool against 102,601 to 167,848 without. Two of those three long attempts never called the advisor; they took 30 and 39 requests, against 10 to 22 elsewhere, which is the run-to-run spread 003 measured on this task, not an effect of the tool. Without that task the two settings match, 1.00×.

### A bug the run found: the limit could not see the advisor's cost

With a local working model the attempt's total cost is unknown, so [`harbor_agent.py`](../harbor_agent.py) reports none, and [`spent.py`](../spent.py) counted every attempt as $0. The $1 limit could therefore not have stopped this run. The real spend was $0.005, so nothing was at risk here, but it was found before a dearer advisor: `spent.py` now uses the advisor's own reported cost when the total is missing, and returns more than any limit when an advised attempt reports no cost at all.

## What changed in the transcripts

Qwen called the advisor 4 times in 48 attempts, once each, always the same way: after it had diagnosed the problem, to check its plan before or while fixing (tool call 4 of 8, 5 of 12, 7 of 10, and 17 of 22, the last on `helper-bugs` after finding all 30 bugs). It never called it before starting or when stuck, and never as a final check. The questions were good: each restated the bug and the planned fix in a few lines, so the advisor needed no more than the transcript it was sent. One reply, on `helper-bugs`, used all 1,500 tokens it was allowed.

All four attempts were solved, as were all 48 without the advisor, so none of the four needed the advice.

## Decision

The advisor stays off by default, as planned. 004a cannot say whether it helps: on tier 1 Qwen has nothing left to gain. It does show the tool is cheap and does no harm when present: one call in twelve attempts, about $0.001 a call with Haiku, and the same tokens per attempt on every task but the noisiest one.

Next, if it is measured again: tasks Qwen fails, such as the tier 2 set where Haiku itself solved 77%, with the decision rule above. 004a-2 with Sonnet is not worth running on tier 1, for the same reason.

## Decision
