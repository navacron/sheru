# Proposal 03: tier 1b, harder local tasks without spending any

**Status:** proposed and approved on 2026-12-28. Step 1, the baseline, is running.

## The problem

Sheru's local tests no longer separate good changes from bad ones.

- **Tier 1 is saturated.** `qwen-local` has solved every tier 1 task in every run since M3, with and without each feature. Tier 1 still catches harm, but it cannot show a gain.
- **The 8-task Terminal-Bench sample is too noisy.** In [ablation 005b](../../evals/ablations/005-subagents.md#what-changed-in-the-transcripts), the two settings behaved the same, since the model never called the tool, yet success differed by 8.3 points and tokens per solved attempt by 0.44 times. With 8 tasks × 3 attempts, only very large effects can be told from chance.

Four ablations in a row (003 to 006) ended "no room to help" or "inconclusive". M7's tuning needs a set where a change of a few points can show.

## The constraint

[Spec 08](../specs/08-evals.md): tasks studied while tuning do not count in a later tier. Tier 2c, the parity run before any claim, is all 89 `terminal-bench@2.0` tasks; it already loses 2a's 10 and 2b's 30. Taking 25 to 30 fresh tasks for local work would leave 2c about 20 tasks that count, too few for a claim.

## The proposal

**Tier 1b: the 37 Terminal-Bench tasks already studied, run on `qwen-local`.** They are spent for 2c either way, so using them costs no tasks that would count later ([list](../../evals/tier1b-tasks.txt)):

- 2a's sample (10), without `qemu-startup` and `qemu-alpine-ssh`, whose setup fails before any agent starts (Debian mirror 404s, in 2a, 006b and 005b).
- 2b's 30, without `torch-pipeline-parallelism`, whose test outlasted its 900 seconds for both harnesses in 2b.

`qwen-local` solved 46% of 2a's 8 in 006b and 005b, so 1b should sit in the middle of the range, where differences show. Claude Haiku 5.5 already has results on all of them, which places Qwen against a stronger model.

**Steps:**

1. **A baseline run, Sheru and Pi, 1 round each, interleaved** (`DATASET=terminal-bench@2.0 TASKS=evals/tier1b-tasks.txt TIER=1b evals/run_tier1.sh 1b 1`). It gives the first comparison with Pi on hard tasks with a local model, and shows which tasks Qwen can solve sometimes. About 5 hours, free.
2. **A noise check:** Sheru against itself, same commit, 3 rounds each (`run_ablation.sh` with a variable nothing reads). It measures how far two identical settings drift on 1b, so later studies know which differences mean something. About 14 hours, free; it can wait until a study needs it.
3. **Later ablations and M7 tuning use 1b** instead of tier 1 plus the 8-task sample. Tier 1 stays as the quick check for harm.

What the noise check is for: if two identical settings differ by up to, say, 5 points and 1.3 times in tokens, a feature needs to beat that to count. Studies would state the bar before they run.

**Not decided here:** dropping tasks Qwen never solves from 1b to save time. They add no signal to an ablation but take long to fail; that choice can wait for step 1's results and would be stated before any study uses the smaller list.

## Changes

- [`evals/tier1b-tasks.txt`](../../evals/tier1b-tasks.txt): the 37 tasks.
- `run_tier1.sh` and `run_ablation.sh`: `TASKS=FILE` runs only the listed tasks of a `DATASET`, and both fetch the tasks and images once first with Harbor's `nop` agent, as `run_paid.py` does. `run_tier1.sh` takes `DATASET` and `TIER` too.

## Step 1 results

[Report](../../evals/reports/2026-12-28-tier1b-1b/summary.md), Sheru `24381bb` and Pi 1.12.0 on `qwen-local`, 1 attempt per task. No setup failed; every exception was a time limit (Sheru 6, Pi 2).

| | Sheru | Pi |
|---|---|---|
| Solved | 15 of 37 (40.5%) | 16 of 37 (43.2%) |
| Tokens per solved attempt | 2.37 M | 0.33 M (Sheru 7.29×) |
| Mean agent time | 542 s | 293 s |

**Success is level.** The two harnesses agree on 34 of 37 tasks. Sheru alone solved `chess-best-move` (Pi ran out of time); Pi alone solved `rstan-to-pystan` (Sheru ran out of time) and `sparql-university`. The difference, −2.7 points (−13.5 to +5.4), is inconclusive.

**Tokens are not level, and the reason is failure.** Sheru's 22 failed attempts used 32.1 M tokens; Pi's 21 used 2.5 M. Eight failed Sheru attempts used 2 M to 5.4 M tokens each. Three reached Sheru's 200-turn limit (`mailman`, `winning-avg-corewars`, `install-windows-3.11`), `video-processing` stopped at 160 turns, and four ran out of time. Pi stops sooner, but not by judgment: on 16 tasks its run ended on a reply that filled the 4,096-token output limit with thinking and no tool call, which ends a Pi run. On `mailman` that happened after 10 k tokens, against Sheru's 4.2 M. The same cut-off ended Sheru's run on 8 tasks. On the 14 tasks both solved, Sheru used 1.96× Pi's tokens, mostly from two tasks (`overfull-hbox` 1.51 M against 0.15 M, `build-cython-ext` 1.39 M against 0.85 M).

So Pi's cheap failures are runs that died early, not a better way of giving up. Two things follow. First, **a cut-off should not end the run**: [#14](https://github.com/navacron/sheru/pull/14) asks for the next step instead, and also stops the context churn that cost Sheru its prompt cache. Second, **when a failing run should stop** is still open: with cut-offs handled, Sheru works longer, and a lower turn limit or a check for progress is what would cut tokens on tasks Qwen cannot solve.

**Against Claude Haiku 5.5.** Of the 29 tasks from 2b, Haiku solved 8 in all 3 of its Sheru attempts that Qwen with Sheru did not solve: both `path-tracing` tasks, `regex-chess`, `openssl-selfsigned-cert`, `llm-inference-batching-scheduler`, `feal-differential-cryptanalysis`, `rstan-to-pystan` and `sparql-university`. Those are where a better harness could still help a small model. `install-windows-3.11` and `protein-assembly` defeated both models with both harnesses.

**Which tasks to keep.** One round cannot say which tasks Qwen solves *sometimes*; 22 failed for both harnesses this time. Whether to drop any stays open until the noise check's 3 rounds show which never pass.

## Step 2: fixes from step 1

Sheru's transcripts and [Pi's source](../references.md) showed three harness problems, fixed in [#14](https://github.com/navacron/sheru/pull/14):

- **A cut-off reply ended the run.** On 8 tasks for Sheru and 16 for Pi, Qwen filled the 4,096-token output limit with thinking and called no tool. Sheru now asks for the next step, up to 2 times in a row ([spec 03](../specs/03-agent.md)).
- **The size estimate ran about 35% low.** For Qwen on code and JSON, the conversation was trimmed every second turn (94 times in 198 turns on `path-tracing`), and each trim lost the prompt cache. Sheru now scales its estimate by the server's count ([spec 04](../specs/04-coding.md)).
- **Cut results were lost.** The context cap cut output without saving it. Now every cut result is saved whole, as Pi does.

A prompt rule was added too: check a result by running it, and install a tool if one is missing. On `sparql-university`, Pi had installed a SPARQL engine with npm while Sheru "verified by reading".

[Report](../../evals/reports/2026-12-29-tier1b-fix1b/summary.md), Sheru `c63003c` and Pi 1.12.0, 1 attempt per task:

| | Sheru | Pi |
|---|---|---|
| Solved | 14 of 37 (baseline 15) | 13 of 37 (baseline 16) |
| Uncached input tokens | 2.9 M (baseline 6.5 M) | 0.8 M |
| Tokens per solved attempt | 2.78 M (7.82 × Pi) | 0.36 M |

- **Success is still level:** +2.7 points (−8.1 to +13.5).
- **Night-to-night noise:** each harness gained and lost about 4 tasks, which is the noise of one attempt.
- **The cut-off nudge** rescued `regex-log` and `polyglot-c-py` in a retest. Tonight's run did not solve them, which is the same noise.
- **Tier 1 still passes:** 16 of 16 for both, at 0.73 × Pi's tokens ([report](../../evals/reports/2026-12-29-tier1-fix/summary.md)).

**Why the token ratio did not fall:**
- On the 11 tasks both solved, Sheru used 2.4 × Pi's tokens, and the same or fewer on 9 of them.
- Failures cost Sheru 32.4 M tokens and Pi 3.7 M.
- Pi ended 17 of its 25 failures on a cut-off. Sheru no longer dies that way, and 7 of its failures ran to the 200-turn limit at about 4 M tokens each.

So the next lever is **when a failing run should stop**: a lower turn limit, or a check for progress. It should be measured on 1b with 3 rounds, since one round moves by about 4 tasks.

