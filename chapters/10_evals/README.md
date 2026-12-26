# 10. Measuring an agent

## Problem

You change the system prompt, try three requests, and two go better. Was the change an improvement?

You cannot tell. An agent does not do the same thing twice. The model samples its words, so the same request gives a different sequence of tool calls each time, and sometimes a different outcome. Three tries by hand say little, and you will remember the ones that confirm what you hoped.

From here on, the chapters add features that cost tokens: a context budget, compaction, skills, subagents. Each needs an answer to "does it help, and is it worth its tokens?" That needs measurement, done the same way each time.

## Background: what a benchmark is

A **benchmark** for coding agents is a set of tasks, and each task has three parts:

- **An instruction**, written as a user would write it: "`average([2, 4])` returns 6 instead of 3. Fix it."
- **An environment**: the files and tools the agent starts with.
- **A hidden test**: a program, run after the agent has finished, that decides whether the task was done. The agent never sees it, so it cannot write code that only satisfies the test.

The result of one attempt is a **reward**, usually 1 for pass and 0 for fail. The headline number is the share of attempts that passed, often called **pass@1**: the chance that one attempt succeeds.

Some benchmarks you will meet:

| Benchmark | Tasks | How success is checked |
|---|---|---|
| [HumanEval](https://github.com/openai/human-eval) | 164 small Python functions to write from a docstring | Unit tests. Too easy for today's models, and probably in their training data. |
| [SWE-bench](https://www.swebench.com/) | Real issues from GitHub projects, such as Django | The project's own tests, including ones added by the fix. *Verified* is a 500-task subset checked by people. |
| [Terminal-Bench](https://www.tbench.ai/) | 89 tasks in version 2.0, each in a Docker container: build a compiler, recover a git history, train a small model | A test script inside the container |

Sheru is measured on Terminal-Bench, because its tasks need the shell, files and long work that coding agents do. Its tasks are run by [Harbor](https://github.com/harbor-framework/harbor), which starts each task's container, runs the agent and then the test.

Things that make measuring hard:

- **Noise.** Run the same agent twice and the scores differ. That is why each task gets several attempts (`-k`), and why a difference needs an interval, not just two numbers.
- **Too few tasks.** Ten tasks can show a large difference but not a small one. Tasks differ in difficulty much more than attempts differ, so more tasks narrow the interval more than more attempts do.
- **Broken tasks.** A test can be wrong, or a task impossible. So every task is checked first: its reference solution (the **oracle**) must pass, and doing nothing (**nop**) must fail.
- **The environment.** The same command behaves differently on macOS and Linux, and a task can depend on the network. Containers make each attempt start from the same state.
- **Time and cost.** An agent can run forever. Each attempt gets a time limit, and running out of time counts as a failure. Tokens are counted, because an agent that solves one more task with three times the tokens may not be better.
- **Contamination.** A public benchmark's tasks may be in a model's training data. Comparing two agents with the *same* model on the same tasks cancels most of that out.
- **Fairness.** Comparing two agents only means something if both get the same model, settings, tasks, time limits and attempts, and if the tasks were chosen before either ran. Sheru's rules for this are in [spec 08](../../docs/specs/08-evals.md#fairness-rules).

## Idea

A bench is a small program that does what Harbor does, without containers. For each attempt, it copies a task's files into a fresh folder, runs the agent there with the instruction, stops it if it runs too long, and then runs the hidden test from outside the folder.

![Each attempt copies a task's files, without its test, into a fresh folder. The agent works there with no one to ask. If it is too slow it is stopped and scores 0. Then the hidden test runs from outside and gives 1 if it passes. Runs are saved, and two runs are compared task by task with a 95% interval](images/bench.svg)

This chapter's code is `bench.py`, not another agent. It runs any agent that can be started as a command, which is also how Harbor runs Sheru and Pi. The agent it measures is [chapter 9's](../09_models/README.md), which gains one thing: a `run` mode.

## Code

**1. The agent needs a mode with no one at the keyboard.** A benchmark has no one to approve a command, so chapter 9's agent gets `run`, which does one task without asking and then stops. That is safe only because the bench gives it a throwaway copy:

```python
async def run_once(client: AsyncOpenAI, profile: Profile, cwd: Path, task: str) -> Usage:
    total = Usage()
    ...  # add up the tokens of every reply
    await agent_loop(client, profile, [User(text=task)], cwd, [OutputCap()], count, show)
    (cwd / ".usage.json").write_text(total.model_dump_json())
    return total
```

The bench cannot see what the agent sends the model, so the agent reports its own tokens in `.usage.json`. Harbor works the same way: each agent's adapter reports its token counts.

**2. A task is a folder.** `instruction.md`, `files/` for the agent, `test.py` to decide, and `solution.py` for the oracle. Four are included:

| Task | What it checks |
|---|---|
| `fix-average` | Find a bug from its symptom |
| `count-errors` | Read data carefully: two non-error lines mention ERROR |
| `add-flag` | Add a command-line option without breaking the old use |
| `rename` | Change a name everywhere, so the program still runs |

**3. The test runs after the agent, from outside.** The fresh folder holds only `files/`, so the agent cannot read or change the test:

```python
shutil.copytree(task / "files", work)  # the agent gets the files, never the test
finished = run(agent_command(agent, task, instruction), work, timeout, log) is not None
passed = finished and run([sys.executable, str(task / "test.py")], work, 60, log) == 0
```

**4. Too slow means stopped, and failed.** `run` starts the agent in its own process group (`start_new_session=True`, as chapter 8's `bash` does), so on a timeout `os.killpg` stops the agent and every command it started. Its standard input is empty, so an agent that asks a question gets no answer instead of waiting forever.

**5. Rounds, not repeats.** `run_all` runs every task once, then every task again, `k` times. If you stop it early, every task has the same number of attempts, give or take one.

**6. Two numbers per run.** Success is the share of attempts that passed. **Tokens per solved attempt** is all the tokens used, including by failed attempts, divided by the attempts that passed: what one success costs.

**7. Compare task by task, with an interval.** `compare` takes each task's success in run A minus its success in run B, and averages those differences. Then it asks how much that average depends on which tasks happened to be chosen. It draws the same number of tasks again at random, with repeats allowed, 10,000 times, and keeps the middle 95% of the averages. This is called a **bootstrap** interval. If it includes 0, the runs may not differ at all.

## Try it

Start a model server first ([setup](../README.md#setup)). The bench and the agent both run from the repository, and save results in the folder you start from:

```bash
REPO=$PWD                       # run this line in the repository
mkdir -p /tmp/sheru-10 && cd /tmp/sheru-10
uv run --project "$REPO" "$REPO/chapters/10_evals/bench.py" check
uv run --project "$REPO" "$REPO/chapters/10_evals/bench.py" run --name first -k 3 -- \
  uv run -q --project "$REPO" "$REPO/chapters/09_models/agent.py" run
```

1. **Check the tasks.** `check` runs the oracle and nop on every task. Each should pass with the oracle and fail with nop, or the task is broken.
2. **Measure chapter 9's agent.** On the qwen-local server used while writing this chapter, the result was:

   ```text
   first: 83% of 12 attempts passed
     add-flag       100%
     count-errors   33%
     fix-average    100%
     rename         100%
     tokens per solved attempt: 3,776
   ```

   Read the logs in `runs/first/`. In `count-errors`, the attempt that passed looked at the log's format first and counted the level column with `awk`. The two that failed trusted `grep -c ERROR`, which also counts an INFO line that mentions an error, and wrote 8 instead of 6.
3. **Run the same agent again, and compare.** Nothing changed, so any difference is noise:

   ```bash
   uv run --project "$REPO" "$REPO/chapters/10_evals/bench.py" run --name again -k 3 -- \
     uv run -q --project "$REPO" "$REPO/chapters/09_models/agent.py" run
   uv run --project "$REPO" "$REPO/chapters/10_evals/bench.py" compare runs/first.json runs/again.json
   ```

   Here the second run passed 67%, and `compare` said `+17% (95% interval +0% to +33%)`. Had the second run been after a change, it would have looked like that change cost 17 points. In one of its failed `rename` attempts, the agent used `sed 's/\barea_sq\b/square_area/'`. macOS's `sed` does not understand `\b`, so nothing changed. The agent then ran `report.py`, which of course still worked, and said it was done. The hidden test found `area_sq` still in `shapes.py`.

With 4 tasks, even the interval is unreliable: resampling can only reuse the differences it has seen, and there are only four. Real comparisons need tens of tasks.

## Token cost

None. The bench adds nothing to the agent's requests, and `run` sends the same 339 tokens per request as chapter 9's chat.

## Exercises

1. Write a fifth task, with its `solution.py`, and run `check`. Then make its test wrong on purpose, and see `check` catch it.
2. Add **pass@k** to `summary`: the share of tasks where at least one of the `k` attempts passed. It is always at least as high as pass@1. Why is it the wrong number for an agent you run once?
3. Measure a change. Add "Check your work before you say you are done." to chapter 9's `SYSTEM`, run the bench, and compare with your first run. Is the difference larger than the one between two runs of the same agent?

## Where this lives in production

[`evals/`](../../evals/README.md) is this bench grown up:

- **[`harbor_agent.py`](../../evals/harbor_agent.py)** is the adapter that lets Harbor run Sheru, as `bench.py` runs chapter 9's agent. It installs Sheru in the task's container, runs `sheru --json --yolo -p` with the instruction, and reads Sheru's token counts back. `--yolo` is the real `run` mode: it never asks, which is acceptable only because each task has its own container.
- **[`local/`](../../evals/local)** has 13 tasks in Harbor's format, for a local model. That is tier 1: free, and run before anything paid.
- **[`run_paid.py`](../../evals/run_paid.py)** runs Terminal-Bench with a hosted model, Sheru and Pi side by side on each task, and stops before passing an approved spending limit.
- **[`report.py`](../../evals/report.py)** is `compare`, with the same bootstrap interval, plus checks of fairness and a written summary. Each report also saves `results.json`, and [`ledger.md`](../../evals/ledger.md) lists every run.
- **[`ablations/`](../../evals/ablations/README.md)** applies exercise 3 to each feature: one study per feature, with it on and off, and the question and decision written down before any run.

Run Sheru's own tier 1 with a local model, from the repository:

```bash
uv sync --group evals      # installs Harbor
PYTHONPATH=. uv run --group evals harbor run -p evals/local -k 3 -n 1 \
  -a evals.harbor_agent:SheruAgent -m local/qwen-local \
  --ae SHERU_BASE_URL=http://host.docker.internal:8000/v1 \
  -o evals/jobs --job-name sheru-tier1
```

Harbor needs Docker, and each task runs in its own container. The [evals README](../../evals/README.md) has the commands for Pi, for comparing, and for the paid tiers. [Spec 08](../../docs/specs/08-evals.md) has the rules: what is measured, how the tasks were chosen, and what a result can claim.

Next: [The context budget](../11_context_budget/README.md). The [tour of the packages](../../docs/codebase.md) shows how chapters 1 to 10 fit together in the real code, and how to add a feature to it.
