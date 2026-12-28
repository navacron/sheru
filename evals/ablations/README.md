# Ablations

An ablation asks one question: does this feature earn its cost? Each study compares Sheru with
the feature on against Sheru with it off, on the same tasks and model, and records what the
feature costs in tokens and what it changes in success. [Spec 08](../../docs/specs/08-evals.md#ablations)
lists the planned studies; the rule is that a feature which adds tokens without a benefit is off
by default.

Every number in a study comes from a report folder in [`../reports`](../reports), whose
`results.json` holds it, so anyone can check it. [`../ledger.md`](../ledger.md) lists every run.

## How to run one

1. **Write the study file first**, from [`TEMPLATE.md`](TEMPLATE.md): the question, the switch,
   the tasks and the decision rule. Commit it before any run, so the rule cannot bend to the
   result (fairness rule 4).
2. **Make the feature switchable** without editing code, with an option or setting such as
   `--no-skills`. Both runs use the same commit.
3. **Run tier 1 first.** It is local and free. Run both settings in interleaved rounds, as
   `evals/run_tier1.sh` does for the two harnesses.
4. **Run a paid tier only with an approved limit.** Use tasks outside the 2b sample for tuning
   (fairness rule 5).
5. **Report** with `evals/report.py --change "<feature> on vs off" <on-jobs> <off-jobs>`. The
   "candidate" is the feature on, and the "baseline" the feature off: both are Sheru.
6. **Update the ledger** with `uv run evals/ledger.py`.
7. **Fill in the study's results and decision**, and link it below.

## What to record

| Measure | Where it comes from | Why |
|---|---|---|
| Fixed tokens, on and off | `scripts/fixed_tokens.py`, or the setting's own count | Sent with every request, so they cost on every turn |
| Tokens per solved attempt | `results.json` | The total cost of success, including any child agents |
| Success difference, with its 95% interval | `results.json` | Whether it helps, and how sure we are |
| Time and turns | `results.json` | Speed matters on local models |
| Cost | `results.json` | Real money on paid tiers |
| Failures that changed | the transcripts | Why it helped or hurt, which numbers alone do not say |

## Studies

| # | Feature | Status | Decision |
|---|---|---|---|
| [001](001-image-input.md) | Image input in `read` and chat | Partly measured | On for models that accept images |
| [002](002-background-processes.md) | Background processes outlive the command | Tier 1 done | No effect on qwen-local: it never started a background job. Undecided; needs the paid run |
| [003](003-summaries.md) | Summaries when the context is full; 003b repeats it on `helper-bugs` | 003 and 003b run | Inconclusive twice: no conversation filled the window, so both settings ran the same code. Tokens differed by 18% with nothing changed, a measure of noise. Elision alone was enough every time it ran (in 004a); summaries stay on, unmeasured |
| [004](004-advisor.md) | An advisor for the working model | 004a run (Haiku advisor), M5 | No room to help: Qwen solved 48 of 48 either way. Called in 4 of 48 attempts, $0.005 in all. Off by default; measure again on tasks Qwen fails |
| [005](005-subagents.md) | Subagents: the `task` tool | 005a and 005b run | Off by default: called in 1 of 72 attempts. With behaviour the same, 005b still differed by +8.3 points and 0.44× tokens: the noise on these tasks. Next: 005c, a prompt line |
| [006](006-todo.md) | A `todo` tool: a plan the model keeps | 006a and 006b run | Off by default. Tier 1: no change, used in 2 of 48. Terminal-Bench: +8.3 points (-8.3 to +29.2), 2.26× tokens; reminders kept failing attempts going 2–3× longer |
