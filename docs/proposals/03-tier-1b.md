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
