"""Chapter 10: measure an agent.

Runs an agent on small tasks, checks each result with a test the agent never sees, and
compares two runs. Each attempt gets a fresh copy of the task's files in a temporary folder.
The agent runs there with no one at the keyboard, so it must not need to ask.

    uv run chapters/10_evals/bench.py check            # every task: oracle passes, nop fails
    uv run chapters/10_evals/bench.py run --name ch9 -k 3 -- \\
        uv run --project . chapters/09_models/agent.py run
    uv run chapters/10_evals/bench.py compare runs/ch9.json runs/other.json
"""

import argparse
import os
import random
import shlex
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from pydantic import BaseModel

TASKS = Path(__file__).parent / "tasks"
RESAMPLES = 10_000


class Attempt(BaseModel):
    task: str
    round: int
    reward: int  # 1 if the hidden test passed, else 0
    seconds: float
    timed_out: bool = False
    input_tokens: int | None = None  # None if the agent did not report them
    output_tokens: int | None = None


class Usage(BaseModel):
    """What an agent may write to .usage.json. Any other fields are ignored."""

    input_tokens: int | None = None
    output_tokens: int | None = None


class Run(BaseModel):
    name: str
    agent: list[str]
    attempts: list[Attempt] = []


# --- Running one attempt ----------------------------------------------------------------------


def run(command: list[str], cwd: Path, timeout: float, log: Path) -> int | None:
    """Run `command` in `cwd`, writing its output to `log`. Its exit code, or None if too slow."""
    with log.open("a") as out:
        out.write(f"$ {shlex.join(command)}\n")
        out.flush()
        process = subprocess.Popen(
            command,
            cwd=cwd,
            stdin=subprocess.DEVNULL,  # an agent that asks gets no answer, not a hang
            stdout=out,
            stderr=subprocess.STDOUT,
            start_new_session=True,  # its own process group, so it can be stopped with its children
        )
        try:
            return process.wait(timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            out.write(f"\n[Stopped after {timeout:.0f}s]\n")
            return None


def agent_command(agent: list[str], task: Path, instruction: str) -> list[str]:
    """The command for one attempt. `oracle` and `nop` are built in, for checking the tasks."""
    if agent == ["oracle"]:
        return [sys.executable, str(task / "solution.py")]
    if agent == ["nop"]:
        return [sys.executable, "-c", "pass"]
    return [*agent, instruction]


def attempt(task: Path, agent: list[str], n: int, timeout: float, logs: Path) -> Attempt:
    log = logs / f"{task.name}-{n}.log"
    log.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(task / "files", work)  # the agent gets the files, never the test
        instruction = (task / "instruction.md").read_text().strip()
        start = time.monotonic()
        finished = run(agent_command(agent, task, instruction), work, timeout, log) is not None
        seconds = time.monotonic() - start
        # The test runs from outside the folder, after the agent has finished.
        passed = finished and run([sys.executable, str(task / "test.py")], work, 60, log) == 0
        usage = work / ".usage.json"
        tokens = Usage.model_validate_json(usage.read_text()) if usage.exists() else Usage()
    return Attempt(
        task=task.name,
        round=n,
        reward=int(passed),
        seconds=round(seconds, 2),
        timed_out=not finished,
        input_tokens=tokens.input_tokens,
        output_tokens=tokens.output_tokens,
    )


def tasks(folder: Path = TASKS) -> list[Path]:
    return sorted(path for path in folder.iterdir() if (path / "instruction.md").exists())


def run_all(name: str, agent: list[str], k: int, timeout: float, out: Path) -> Run:
    """Every task once per round, k rounds. If you stop it early, no task is ahead by two."""
    result = Run(name=name, agent=agent)
    logs = out / name
    logs.mkdir(parents=True, exist_ok=True)
    print(f"{name}: {shlex.join(agent)}")
    for r in range(1, k + 1):
        for task in tasks():
            a = attempt(task, agent, r, timeout, logs)
            result.attempts.append(a)
            outcome = "pass" if a.reward else "out of time" if a.timed_out else "fail"
            print(f"round {r}  {task.name:<14} {outcome:<12} {a.seconds:6.1f}s", flush=True)
    (out / f"{name}.json").write_text(result.model_dump_json(indent=2))
    return result


# --- Summing up -------------------------------------------------------------------------------


def by_task(result: Run) -> dict[str, float]:
    """Each task's share of attempts that passed."""
    rewards: dict[str, list[int]] = {}
    for a in result.attempts:
        rewards.setdefault(a.task, []).append(a.reward)
    return {task: statistics.fmean(values) for task, values in rewards.items()}


def tokens_per_solved(result: Run) -> float | None:
    """All the tokens used, divided by the attempts that passed: what one success costs."""
    solved = sum(a.reward for a in result.attempts)
    counts = [(a.input_tokens, a.output_tokens) for a in result.attempts]
    if not solved or any(i is None or o is None for i, o in counts):
        return None
    return sum(i + o for i, o in counts) / solved  # type: ignore[operator]


def summary(result: Run) -> str:
    success = statistics.fmean(a.reward for a in result.attempts)
    cost = tokens_per_solved(result)
    lines = [f"{result.name}: {success:.0%} of {len(result.attempts)} attempts passed"]
    lines += [f"  {task:<14} {share:.0%}" for task, share in sorted(by_task(result).items())]
    lines.append(f"  tokens per solved attempt: {cost:,.0f}" if cost else "  tokens: not reported")
    return "\n".join(lines)


def compare(a: Run, b: Run, seed: int = 0) -> tuple[float, float, float]:
    """a minus b in success, task by task, with a 95% interval from resampling the tasks."""
    share_a, share_b = by_task(a), by_task(b)
    shared = sorted(share_a.keys() & share_b.keys())
    if not shared:
        raise SystemExit("The two runs have no tasks in common")
    differences = [share_a[task] - share_b[task] for task in shared]
    rng = random.Random(seed)  # the same interval every time for the same results
    means = sorted(
        statistics.fmean(rng.choices(differences, k=len(differences))) for _ in range(RESAMPLES)
    )
    low, high = means[int(0.025 * RESAMPLES)], means[int(0.975 * RESAMPLES) - 1]
    return statistics.fmean(differences), low, high


# --- Command line -----------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(description="Measure an agent on small tasks.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="every task should pass with oracle and fail with nop")
    run_parser = commands.add_parser("run", help="run an agent on every task")
    run_parser.add_argument("--name", required=True)
    run_parser.add_argument("-k", type=int, default=3, help="attempts per task")
    run_parser.add_argument("--timeout", type=float, default=300, help="seconds per attempt")
    run_parser.add_argument("--out", type=Path, default=Path("runs"))
    run_parser.add_argument("agent", nargs=argparse.REMAINDER, help="-- then the agent command")
    compare_parser = commands.add_parser("compare", help="compare two saved runs")
    compare_parser.add_argument("a", type=Path)
    compare_parser.add_argument("b", type=Path)
    args = parser.parse_args()

    if args.command == "check":
        with tempfile.TemporaryDirectory() as tmp:
            oracle = run_all("oracle", ["oracle"], 1, 60, Path(tmp))
            nop = run_all("nop", ["nop"], 1, 60, Path(tmp))
        good = all(a.reward == 1 for a in oracle.attempts) and not any(
            a.reward for a in nop.attempts
        )
        print("Every task is sound." if good else "Fix the tasks above before measuring.")
        return 0 if good else 1
    if args.command == "run":
        agent = args.agent[1:] if args.agent[:1] == ["--"] else args.agent
        if not agent:
            parser.error("give the agent command after --")
        print(summary(run_all(args.name, agent, args.k, args.timeout, args.out)))
        return 0
    a, b = (Run.model_validate_json(path.read_text()) for path in (args.a, args.b))
    print(summary(a), summary(b), sep="\n\n")
    mean, low, high = compare(a, b)
    print(f"\n{a.name} minus {b.name}: {mean:+.0%} (95% interval {low:+.0%} to {high:+.0%})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
