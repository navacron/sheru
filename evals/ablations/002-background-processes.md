# 002. Background processes outlive the command

**Status:** tier 1 done: no effect, because the model never started a background job. Undecided until the paid run. **Date:** 2026-12-26.

## Question

Sheru's `bash` kills a command's whole process group when the command ends ([`shell.py`](../../packages/sheru-coding/src/sheru_coding/shell.py)), so `slow-job &` or `nohup slow-job &` dies at once. Pi's `bash` kills the process tree only on a timeout or a cancel, and stops what is left when the agent exits.

In [2b](../reports/2026-12-26-2b-haiku/summary.md#finding-background-processes), Sheru's model started background processes in 8 of the 30 tasks. On `query-optimize` it ran the slow original query in the background to check its answer, the process was killed, and it waited for a result that never came, until the task's time ran out. Pi passed that task 3 of 3, without running the original query at all.

Should background processes keep running after the command that started them, until the agent's run ends? It should be on by default if success does not fall, and no attempt is harmed by processes left running.

## Setup

- **Switch:** `SHERU_KEEP_BACKGROUND=1`, passed to Harbor with `--ae`. Off by default. When on, the group is killed only on a timeout or a cancel, and every group still running is killed when Sheru exits, as Pi does. The command also returns when the shell exits, even if a background job still holds its output, instead of waiting for the job. The tool's description does not change, so fixed tokens are the same: 509.
- **Commit:** one commit with the switch, used for both settings.
- **Tasks and model:** not 2b's tasks (fairness rule 5: no tuning on the tasks that showed the problem).
  1. Tier 1 on `qwen-local`, 14 tasks × 3: the 13 existing tasks, plus [`slow-report`](../local/slow-report), new. Its `report.py` takes about 3 minutes, longer than `bash`'s default limit, and the agent must write a fast version with exactly the same output. Its test also checks that nothing running `report.py` is left afterwards. Off runs first, then on, on the same commit.
  2. If tier 1 shows no harm, a paid run on Terminal-Bench tasks in neither 2a nor 2b, chosen with a recorded seed before it runs, after approval of its limit.
- **Decision rule:** on by default if the success interval on the paid run stays above -5 points, tokens per solved attempt rise by at most 10%, and no test fails because of a process left running.

A related question, measured separately if this one is on: should `bash`'s 120-second default time limit say how to continue? Today it ends with `[Stopped after 120 seconds]`. Pi has no default limit.

## Results

Tier 1 on `qwen-local`, 14 tasks × 3, commit `cb4ac1d`, run with [`run_ablation.sh`](../run_ablation.sh). Report: [`2026-12-26-ablation-002`](../reports/2026-12-26-ablation-002/summary.md).

| | Feature on | Feature off |
|---|---|---|
| Fixed tokens | 509 | 509 |
| Success | 100% (42/42) | 100% (42/42) |
| Tokens per solved attempt | 11,285 | 8,930 |
| Mean time | 31.5 s | 26.4 s |
| Cost | local | local |

Difference in success: +0.0 points (95% interval +0.0 to +0.0). Tokens per solved attempt: 1.26 times with it on, above the 10% limit.

## What changed in the transcripts

Nothing the switch could cause. In all 247 `bash` calls, on and off, the model never started a background job: no `&` at the end of a command, no `nohup`, no `setsid`. The few commands with an `&` had it inside a Python string. With no background job, the switch runs the same code path, so the two settings differ only in the model's own randomness.

The token gap comes from that randomness, mostly in one task. On `incident-triage`, two "on" attempts were long (68,951 and 51,242 tokens, against 20,081 to 29,630 off). Without that task, tokens per attempt are 8,555 on and 7,727 off. A 1.26 ratio from 42 attempts a side, with no difference in what ran, shows how wide token noise is at k=3 on a local model.

`slow-report` did not draw out the behavior it was written for. In all six attempts, Qwen read `report.py`, saw the nested loop, wrote the fast version and ran only that, once or twice. It never ran the slow original, so it never needed to run anything in the background. Haiku in 2b checked its work against the slow original; Qwen trusts its reading. A task that needs a slow process to keep running, such as a server the tests talk to, would test this better.

**A bug that could not show here.** Eval containers run Python 3.12, and before 3.13 asyncio's `process.wait()` also waits for the output pipe to close. With the switch on, a background job keeps that pipe open, so the command would have waited until its time limit instead of returning. No attempt started a background job, so no result above is affected, but the paid run would have been. Fixed after this run (the shell is now polled with `returncode`), and the test suite now also runs on 3.12.

## Decision

None yet. Tier 1 shows no harm, but also no evidence either way, because nothing ran in the background. The switch stays off by default. The question needs a model that starts background jobs, as Haiku did in 8 of 30 tasks: that is step 2, the paid run, which waits for approval of its limit. Before it, add a tier 1 task that needs a long-running process, such as starting a server and querying it, so a local model has a reason to use one.
