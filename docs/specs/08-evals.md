# 08. Evals

## What we claim

A leaderboard score mostly measures the model. The useful question is: **with the same model, tasks and limits, how does Sheru compare with Pi?**

| Measure | Target |
|---|---|
| Success rate | The 95% confidence interval for (Sheru − Pi) stays above −5 percentage points |
| Tokens per solved task | At most 1.10 × Pi |
| Fixed prompt and core tools | At most 1,500 tokens |

If the interval is too wide to decide, the result is "inconclusive", not "matches".

## Tiers

| Tier | Runs | Tasks | Cost |
|---|---|---|---|
| 0 | Every change | Unit tests, token budget, scripted sessions | Free |
| 1 | Before merging behavior changes | About 10 small tasks in `evals/local/`, local model, 3 attempts | Free |
| 1b | Ablations and tuning (proposed, [03](../proposals/03-tier-1b.md)) | The 37 Terminal-Bench tasks 2a and 2b already used ([list](../../evals/tier1b-tasks.txt)), local model | Free |
| 2a | To check the setup | `terminal-bench-sample@2.0`, 10 tasks, 1 attempt | Paid, small |
| 2b | At milestones | 30 tasks from `terminal-bench@2.0`, 3 attempts, Sheru and Pi | Paid |
| 2c | Before claiming parity | All 89 `terminal-bench@2.0` tasks, 3 attempts, Sheru and Pi | Paid |
| 2d | After 2c | A fixed sample of `swebench-verified@1.0` | Paid |

Tier 1 tasks cover finding a bug, a multi-file change, a refactor, a long log, a failing test, an image, and work that needs more context than the window holds. Each has a hidden test that decides success.

- **Context beyond the window:** `grep` must not be enough to solve these. long-log does not qualify, because `grep` finds its answer.
- **The image task** runs with image input on for both harnesses. Harbor writes Pi's settings for a custom server without image input, so `evals/pi_agent.py` adds it. The report says so, as rule 7 asks.

The local model used so far is `qwen-local` (Qwen4-35B-A3B, UD-Q4_K_M), which passes `sheru doctor` and accepts images. The first candidate was Qwen3.5-9B at 4-bit, for memory headroom on a 24 GB Mac. A small model may solve too few tasks to separate harnesses, so tier 1 is mainly for catching regressions.

## Harbor

Sheru runs in [Harbor](https://github.com/harbor-framework/harbor), which already includes a Pi agent. Our adapter subclasses `BaseInstalledAgent`:

```python
from typing import override

from harbor.agents.installed.base import BaseInstalledAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext


class SheruAgent(BaseInstalledAgent):
    @staticmethod
    @override
    def name() -> str:
        return "sheru"

    @override
    async def install(self, environment: BaseEnvironment) -> None:
        """Install uv and the Sheru wheel built from the current commit."""

    @override
    async def run(
        self, instruction: str, environment: BaseEnvironment, context: AgentContext
    ) -> None:
        """Run `sheru --json --yolo -p`, then copy usage into `context`."""
```

```bash
harbor run -d terminal-bench-sample@2.0 \
  -a evals.harbor_agent:SheruAgent -m "$MODEL" -n 2
```

Harbor's `n_input_tokens` includes cached tokens, so the adapter adds Sheru's three input counts together. `--yolo` is acceptable here because each task runs in its own container.

## Fairness rules

1. Same model version, provider, reasoning setting, output limit, time limit and turn limit for both.
2. Same machine type and concurrency. Runs of the two harnesses are interleaved, so a slow provider affects both.
3. Versions are pinned and recorded: Sheru commit, Pi version, Harbor version, dataset version.
4. The task sample is chosen once with a recorded seed, before any results are seen.
5. No prompt text aimed at specific benchmark tasks. Tuning uses tier 1 and tasks outside the 2b sample.
6. Every attempt counts, including timeouts and crashes. Only failures of the infrastructure itself are rerun, for both harnesses, and they are listed.
7. Pi runs with its defaults, and any change is stated.

## Report

Each run writes `evals/reports/<date>-<name>/` with the raw results, configuration and a summary:

- Success rate, and the paired difference with a 95% interval from resampling tasks
- Tokens per solved task: total tokens over all attempts divided by solved attempts
- Uncached, cached and output tokens, cost, turns and time
- Failure categories, from reading failed transcripts

`summary.md` is for people. `results.json` holds the same numbers for scripts, with each task's rewards and Sheru's fixed tokens measured at the commit that ran. [`evals/ledger.md`](../../evals/ledger.md), built by `evals/ledger.py`, lists every run in one table, so the effect of each milestone and feature can be followed over time.

## Ablations

Each feature is run on and off with the same tasks and model:

| Feature | Question |
|---|---|
| Subagents | Do they raise success or lower total tokens, including the children's? |
| `todo` tool | Does a plan the model keeps raise success on long tasks, for a local model? ([006](../../evals/ablations/006-todo.md)) |
| `mcp` tool or `direct` | At what number of tools does the fixed tool become cheaper? |
| Notes | Do they help on related tasks run one after another? |
| Elision before summarizing | Does it save tokens without losing success? |

A feature that adds tokens without a benefit is off by default.

Each study is a file in [`evals/ablations/`](../../evals/ablations/README.md), written from its template before the runs: the question, the switch, the tasks and the decision rule. Afterwards it records fixed tokens, tokens per solved attempt, the success difference with its interval, time, cost and what changed in the transcripts, all taken from reports' `results.json`. Both settings run on the same commit. MCP ablations compare Sheru only with itself, because Harbor's Pi agent uses a separate MCP adapter.

## Spending

- No paid run starts without an estimate and your approval.
- Estimates come from the latest 2a run. On 2026-12-25 it averaged $0.005 per attempt with Claude Haiku 5.5.
- Tasks studied while tuning do not count in a later tier. 2b leaves out the 10 tasks of the 2a sample.
- Estimates before 2a used other figures. Before that, one [published figure](../research.md#published-measurements) is $0.67 per attempt for Pi with Claude Fable 5 on SWE-bench Lite. At that rate, 2b is 180 attempts, or about $120, and 2c is 534 attempts, or about $360. Other models and tasks will differ.
- The runner stops launching attempts when it reaches the approved limit. Attempts already running may go slightly over.

## Known risks

- **ARM Macs.** Benchmark images may need slow x86 emulation. Check with 2a, and use a cloud x86 machine if needed.
- **Contamination.** Models may have seen these benchmarks. This affects absolute scores more than a same-model comparison.
- **A moving target.** Pi changes quickly, so every claim names the version tested.
