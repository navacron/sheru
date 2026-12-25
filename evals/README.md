# Evals

How Sheru is measured against Pi. The rules are in [spec 08](../docs/specs/08-evals.md). Run everything from the repository root. You need Docker.

```bash
uv sync --group evals      # installs Harbor 0.31.0 next to Sheru
```

## Tier 1: local tasks, local model, free

[`local/`](local) has 13 small tasks in Harbor's format: two bugs found from a symptom, a failing test suite, a change across files, a new command-line option, a refactor, a long log, a description to implement, a file far larger than the context window, a data report, an error shown only in a screenshot, and two tasks that need more than a 32K context: 24 incident reports to sort, and 20 failing tests to fix. Each task's hidden test decides success, and every task has a reference solution.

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
  -a pi --ak version=1.12.0 -m openai/qwen-local \
  --base-url http://host.docker.internal:8000/v1 --api-format openai_chat_completions \
  --api-key-name LOCAL_KEY --ak context_window=32768 --ak max_output_tokens=4096 \
  -o evals/jobs --job-name pi-tier1
```

Pin Pi's version: Harbor installs npm's `latest` otherwise, and that changed in the middle of one run. `evals/run_tier1.sh` also turns image input on for both: `SHERU_IMAGE_INPUT=1` for Sheru, and [`pi_agent.py`](pi_agent.py) for Pi, because Harbor's settings for a custom server leave it off. The context window and output limit match what Sheru assumes for a local model ([`local_profile`](../packages/sheru-ai/src/sheru_ai/openai_compat.py)), as fairness rule 1 requires.

**Compare:**

```bash
uv run evals/report.py --name tier1-qwen evals/jobs/sheru-tier1 evals/jobs/pi-tier1
```

This writes `evals/reports/<date>-tier1-qwen/` with `summary.md`, `results.json` and the raw results, including each attempt's transcript. Thirteen tasks are too few to show a small difference, so tier 1 mostly catches regressions.

## Tier 2: Terminal-Bench, hosted model, paid

No paid run starts without a cost estimate and your approval ([spending rules](../docs/specs/08-evals.md#spending)). Tier 2a is 10 tasks, 1 attempt each, for both harnesses: 20 attempts.

Put the key in a private file once, in your own terminal:

```bash
printf 'export ANTHROPIC_API_KEY=%s\n' 'sk-ant-...' > ~/.config/sheru/secrets.env
chmod 600 ~/.config/sheru/secrets.env
```

Then run with the approved limit:

```bash
uv run --group evals evals/run_paid.py --name 2a-haiku --limit 15 \
  --dataset terminal-bench-sample@2.0 --model anthropic/claude-haiku-5-5
uv run evals/report.py --name 2a-haiku evals/jobs/2a-haiku-sheru evals/jobs/2a-haiku-pi
```

Tier 2b is 30 tasks from the full `terminal-bench@2.0`, chosen once by [`pick_tasks.py`](pick_tasks.py) with a recorded seed and listed in [`tier2b-tasks.txt`](tier2b-tasks.txt), with 3 attempts each:

```bash
uv run --group evals evals/run_paid.py --name 2b-haiku --limit 10 --attempts 3 \
  --dataset terminal-bench@2.0 --tasks evals/tier2b-tasks.txt --model anthropic/claude-haiku-5-5
```

For each task, `run_paid.py` starts Sheru and Pi together, so a slow provider affects both (fairness rule 2). With `--attempts`, each round runs every task once. Before each task it adds up what finished attempts cost, as each harness reports it, doubled to allow for long-prompt rates, and stops if the next pair could pass the limit. The key is read from the environment by both agents, so it is never on a command line or in a saved job file. `report.py` also replaces every environment value in the copies it makes.

Terminal-Bench images are built for x86. On an ARM Mac they run under emulation: slower, but equally for both harnesses.

## Records

- **`reports/<date>-<name>/`:** `summary.md` to read, `results.json` for scripts, and `raw/` with every attempt.
- **[`ledger.md`](ledger.md):** every run in one table, rebuilt with `uv run evals/ledger.py` after each report.
- **[`ablations/`](ablations/README.md):** one study per feature, on against off, with its token cost and effect on success.

## How the adapter works

[`harbor_agent.py`](harbor_agent.py) builds wheels from the current checkout and installs them with uv inside each task container. It then runs `sheru --json --yolo -p -` with the instruction on stdin. `--yolo` is acceptable because each task has its own container. The adapter records the commit (marked `-dirty` if the tree has changes) as Sheru's version, and reads usage from the final `result` line. Harbor counts cached tokens as input, so the adapter adds Sheru's three input counts together.
