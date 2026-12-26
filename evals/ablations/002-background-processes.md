# 002. Background processes outlive the command

**Status:** running. **Date:** 2026-12-26.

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

| | Feature on | Feature off |
|---|---|---|
| Fixed tokens | | |
| Success | | |
| Tokens per solved attempt | | |
| Mean time | | |
| Cost | | |

Difference in success: not yet run.

## What changed in the transcripts

## Decision
