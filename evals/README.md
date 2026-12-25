# Evals

How Sheru is measured against Pi. The rules are in [spec 08](../docs/specs/08-evals.md). Run everything from the repository root. You need Docker.

```bash
uv sync --group evals      # installs Harbor 0.31.0 next to Sheru
```

## Tier 1: local tasks, local model, free

[`local/`](local) has 10 small tasks in Harbor's format: two bugs found from a symptom, a failing test suite, a change across files, a new command-line option, a refactor, a long log, a description to implement, a file far larger than the context window, and a data report. Each task's hidden test decides success, and every task has a reference solution.

**Check the tasks** after changing them. Every task should score 1 with `oracle` and 0 with `nop`:

```bash
uv run --group evals harbor run -p evals/local -a oracle -o evals/jobs --job-name oracle
uv run --group evals harbor run -p evals/local -a nop -o evals/jobs --job-name nop
```

**Run Sheru.** The containers reach a model server on your Mac through `host.docker.internal`. Some servers refuse that name until you allow it, for example with `--allowed-host host.docker.internal`.

```bash
PYTHONPATH=. uv run --group evals harbor run -p evals/local -k 3 -n 1 \
  -a evals.harbor_agent:SheruAgent -m local/qwen-local \
  --ae SHERU_BASE_URL=http://host.docker.internal:8000/v1 \
  -o evals/jobs --job-name sheru-tier1
```

`-k 3` gives each task 3 attempts. `-n 1` runs one at a time, because a local server handles one request well, not several.

**Run Pi** on the same server and limits. Pi needs the name of a variable that holds an API key, even when the server ignores it:

```bash
export LOCAL_KEY=not-needed
uv run --group evals harbor run -p evals/local -k 3 -n 1 \
  -a pi -m openai/qwen-local \
  --base-url http://host.docker.internal:8000/v1 --api-format openai_chat_completions \
  --api-key-name LOCAL_KEY --ak context_window=32768 --ak max_output_tokens=4096 \
  -o evals/jobs --job-name pi-tier1
```

The context window and output limit match what Sheru assumes for a local model ([`local_profile`](../packages/sheru-ai/src/sheru_ai/openai_compat.py)), as fairness rule 1 requires.

**Compare:**

```bash
uv run evals/report.py --name tier1-qwen evals/jobs/sheru-tier1 evals/jobs/pi-tier1
```

This writes `evals/reports/<date>-tier1-qwen/` with `summary.md` and the raw results, including each attempt's transcript. Ten tasks are too few to show a small difference, so tier 1 mostly catches regressions.

## Tier 2: Terminal-Bench, hosted model, paid

No paid run starts without a cost estimate and your approval ([spending rules](../docs/specs/08-evals.md#spending)). Tier 2a is 10 tasks, 1 attempt each, for both harnesses: 20 attempts.

```bash
PYTHONPATH=. uv run --group evals harbor run -d terminal-bench-sample@2.0 -n 2 \
  -a evals.harbor_agent:SheruAgent -m anthropic/claude-haiku-5-5 \
  --ae ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" -o evals/jobs --job-name sheru-2a
uv run --group evals harbor run -d terminal-bench-sample@2.0 -n 2 \
  -a pi -m anthropic/claude-haiku-5-5 -o evals/jobs --job-name pi-2a
uv run evals/report.py --name 2a-haiku evals/jobs/sheru-2a evals/jobs/pi-2a
```

Run the two jobs one after the other at the same concurrency, or interleave them, so a slow provider affects both (fairness rule 2).

## How the adapter works

[`harbor_agent.py`](harbor_agent.py) builds wheels from the current checkout and installs them with uv inside each task container. It then runs `sheru --json --yolo -p -` with the instruction on stdin. `--yolo` is acceptable because each task has its own container. The adapter records the commit (marked `-dirty` if the tree has changes) as Sheru's version, and reads usage from the final `result` line. Harbor counts cached tokens as input, so the adapter adds Sheru's three input counts together.
