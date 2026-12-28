"""Compare Harbor runs of two harnesses, as docs/specs/08-evals.md describes.

    uv run evals/report.py --name tier1-qwen evals/jobs/sheru-tier1 evals/jobs/pi-tier1

The first folder is the candidate (Sheru), the second the baseline (Pi). Each folder can hold
one Harbor job or several, such as interleaved rounds. Writes
evals/reports/<date>-<name>/summary.md for people, results.json for scripts, and copies the raw
results next to them. evals/ledger.py collects every results.json into evals/ledger.md.

To add results.json to an older report without rewriting its summary:

    R=evals/reports/2026-12-25-tier1-qwen2/raw
    uv run evals/report.py --results-only --name tier1-qwen2 $R/qwen2-sheru $R/qwen2-pi
"""

import argparse
import json
import random
import re
import shutil
import statistics
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

TARGET = -0.05  # the interval for (candidate - baseline) must stay above this
RESAMPLES = 10_000
SEED = 2026
ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Attempt:
    task: str
    reward: float
    input_tokens: int  # including cached, as Harbor counts them
    cached_tokens: int
    output_tokens: int
    cost: float | None
    seconds: float | None
    turns: int | None
    exception: str | None


@dataclass
class Run:
    label: str
    agent: str
    version: str
    model: str
    attempts: list[Attempt] = field(default_factory=list)

    def by_task(self) -> dict[str, list[Attempt]]:
        tasks: dict[str, list[Attempt]] = {}
        for attempt in self.attempts:
            tasks.setdefault(attempt.task, []).append(attempt)
        return tasks


def seconds(stage: dict | None) -> float | None:
    if not stage or not stage.get("started_at") or not stage.get("finished_at"):
        return None
    start, end = (datetime.fromisoformat(stage[k]) for k in ("started_at", "finished_at"))
    return (end - start).total_seconds()


def logged_usage(log: Path) -> dict:
    """For an attempt Harbor stopped at its time limit, which leaves agent_result empty: the
    usage of each finished request, from Sheru's own log, counted as Harbor counts it."""
    if not log.exists():
        return {}
    total = {"n_input_tokens": 0, "n_cache_tokens": 0, "n_output_tokens": 0}
    turns = 0
    for line in log.read_text().splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") != "turn_end":
            continue
        usage = event["usage"]
        total["n_input_tokens"] += (
            usage["input_tokens"] + usage["cache_read_tokens"] + usage["cache_write_tokens"]
        )
        total["n_cache_tokens"] += usage["cache_read_tokens"]
        total["n_output_tokens"] += usage["output_tokens"]
        turns += 1
    return total | {"metadata": {"turns": turns}} if turns else {}


def load(job: Path) -> Run:
    """Read every trial under `job`, which may hold several Harbor jobs (rounds)."""
    trials = [(p, json.loads(p.read_text())) for p in sorted(job.glob("**/result.json"))]
    trials = [(p, t) for p, t in trials if "task_name" in t]  # each job also writes a summary
    if not trials:
        raise SystemExit(f"No trial results in {job}")
    run: Run | None = None
    for path, data in trials:
        info = data.get("agent_info") or {}
        if run is None:
            run = Run(
                label=info.get("name", job.name),
                agent=info.get("name", "?"),
                version=info.get("version") or "?",
                model=(info.get("model_info") or {}).get("name") or "?",
            )
        agent = data.get("agent_result") or {}
        if agent.get("n_input_tokens") is None:  # stopped at the time limit: no usage recorded
            agent = logged_usage(path.parent / "agent/sheru.jsonl") or agent
        rewards = (data.get("verifier_result") or {}).get("rewards") or {}
        exception = (data.get("exception_info") or {}).get("exception_type")
        run.attempts.append(
            Attempt(
                task=data["task_name"],
                reward=float(rewards.get("reward", 0.0)),  # every attempt counts, crashes too
                input_tokens=agent.get("n_input_tokens") or 0,
                cached_tokens=agent.get("n_cache_tokens") or 0,
                output_tokens=agent.get("n_output_tokens") or 0,
                cost=agent.get("cost_usd"),
                seconds=seconds(data.get("agent_execution")),
                turns=(agent.get("metadata") or {}).get("turns"),
                exception=exception,
            )
        )
    assert run is not None
    return run


def success(run: Run) -> float:
    return statistics.fmean(a.reward for a in run.attempts)


def paired_difference(candidate: Run, baseline: Run) -> tuple[float, float, float, int]:
    """Mean of per-task (candidate - baseline) success, and a 95% interval by resampling tasks."""
    a, b = candidate.by_task(), baseline.by_task()
    tasks = sorted(set(a) & set(b))
    if not tasks:
        raise SystemExit("The two runs have no tasks in common")
    differences = [
        statistics.fmean(x.reward for x in a[t]) - statistics.fmean(x.reward for x in b[t])
        for t in tasks
    ]
    rng = random.Random(SEED)
    means = sorted(
        statistics.fmean(rng.choices(differences, k=len(differences))) for _ in range(RESAMPLES)
    )
    low, high = means[int(0.025 * RESAMPLES)], means[int(0.975 * RESAMPLES) - 1]
    return statistics.fmean(differences), low, high, len(tasks)


def verdict(low: float, high: float) -> str:
    if low > TARGET:
        return "meets the target: the whole interval is above -5 points"
    if high < TARGET:
        return "misses the target: the whole interval is below -5 points"
    return "inconclusive: the interval crosses -5 points"


def tokens_per_solved(run: Run) -> float | None:
    solved = sum(a.reward for a in run.attempts)
    total = sum(a.input_tokens + a.output_tokens for a in run.attempts)
    return total / solved if solved else None


def cost(run: Run) -> str:
    """Unknown only if an attempt that used tokens has no price. Unused attempts cost nothing."""
    used = [a for a in run.attempts if a.input_tokens or a.output_tokens]
    if any(a.cost is None for a in used):
        return "unknown"
    return f"${sum(a.cost or 0 for a in used):.3f}"


def table(runs: list[Run]) -> list[str]:
    def number(value: float | None, digits: int = 0) -> str:
        return "n/a" if value is None else f"{value:,.{digits}f}"

    def total(run: Run, name: str) -> int:
        return sum(getattr(a, name) for a in run.attempts)

    def mean(values: list) -> float | None:
        present = [v for v in values if v is not None]
        return statistics.fmean(present) if present else None

    rows = [
        ("Attempts", lambda r: str(len(r.attempts))),
        ("Success", lambda r: f"{100 * success(r):.1f}%"),
        ("Tokens per solved attempt", lambda r: number(tokens_per_solved(r))),
        (
            "Uncached input tokens",
            lambda r: f"{total(r, 'input_tokens') - total(r, 'cached_tokens'):,}",
        ),
        ("Cached input tokens", lambda r: f"{total(r, 'cached_tokens'):,}"),
        ("Output tokens", lambda r: f"{total(r, 'output_tokens'):,}"),
        (
            "Cost",
            cost,
        ),
        ("Mean agent time", lambda r: number(mean([a.seconds for a in r.attempts]), 1) + " s"),
        ("Mean turns", lambda r: number(mean([a.turns for a in r.attempts]), 1)),
        ("Exceptions", lambda r: str(sum(1 for a in r.attempts if a.exception))),
    ]
    lines = ["| | " + " | ".join(r.label for r in runs) + " |", "|---" * (len(runs) + 1) + "|"]
    lines += [f"| {name} | " + " | ".join(cell(r) for r in runs) + " |" for name, cell in rows]
    return lines


def exclude(run: Run, tasks: set[str]) -> Run:
    kept = [a for a in run.attempts if a.task.split("/")[-1] not in tasks]
    return Run(run.label, run.agent, run.version, run.model, kept)


def excluded_section(excluded: dict[str, str]) -> list[str]:
    if not excluded:
        return []
    lines = [
        "## Excluded",
        "",
        "Failures of the setup itself, for both harnesses (fairness rule 6):",
        "",
    ]
    return [*lines, *(f"- {task}: {why}" for task, why in excluded.items()), ""]


def summary(
    candidate: Run, baseline: Run, jobs: list[Path], excluded: dict[str, str] | None = None
) -> str:
    mean, low, high, n = paired_difference(candidate, baseline)
    tokens = [tokens_per_solved(r) for r in (candidate, baseline)]
    ratio = f"{tokens[0] / tokens[1]:.2f}" if all(tokens) else "n/a"
    lines = [
        f"# {candidate.label} vs {baseline.label}",
        "",
        f"- **Candidate:** {candidate.agent} `{candidate.version}`, model `{candidate.model}`",
        f"- **Baseline:** {baseline.agent} `{baseline.version}`, model `{baseline.model}`",
        f"- **Jobs:** {', '.join(f'`{j}`' for j in jobs)}",
        "",
        "## Result",
        "",
        f"Success difference over {n} tasks: **{100 * mean:+.1f} points**, "
        f"95% interval {100 * low:+.1f} to {100 * high:+.1f}. Verdict: {verdict(low, high)}.",
        "",
        f"Tokens per solved attempt: {ratio} times the baseline (target: at most 1.10).",
        "",
        *table([candidate, baseline]),
        "",
        *excluded_section(excluded or {}),
        "## Per task",
        "",
        f"| Task | {candidate.label} | {baseline.label} |",
        "|---|---|---|",
    ]
    a, b = candidate.by_task(), baseline.by_task()
    for task in sorted(set(a) | set(b)):
        cells = [
            " ".join("✓" if x.reward >= 1 else "✗" for x in run.get(task, [])) or "-"
            for run in (a, b)
        ]
        lines.append(f"| {task} | {cells[0]} | {cells[1]} |")
    problems = [
        (run.label, x) for run in (candidate, baseline) for x in run.attempts if x.exception
    ]
    if problems:
        lines += [
            "",
            "## Exceptions",
            "",
            "Counted as failures. Read each transcript before rerunning anything.",
            "",
        ]
        lines += [f"- {label}: {x.task}: {x.exception}" for label, x in problems]
    return "\n".join(lines) + "\n"


def fixed_tokens(version: str) -> dict | None:
    """Tokens sent with every request by the Sheru version that ran, measured at its commit.

    A `-dirty` version is measured at its commit; spec 08 says to note what was uncommitted.
    """
    commit = version.removesuffix("-dirty")
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        return None
    with tempfile.TemporaryDirectory() as folder:
        checkout = Path(folder) / "sheru"
        git = ["git", "-C", str(ROOT)]
        try:
            subprocess.run(
                [*git, "worktree", "add", "--detach", str(checkout), commit],
                check=True,
                capture_output=True,
            )
            measured = subprocess.run(
                ["uv", "run", "-q", "--project", str(checkout), "python"]
                + [str(ROOT / "scripts/fixed_tokens.py")],
                check=True,
                capture_output=True,
                text=True,
            )
            return json.loads(measured.stdout) | {"commit": commit}
        except (subprocess.CalledProcessError, ValueError):
            return None
        finally:
            subprocess.run(
                [*git, "worktree", "remove", "--force", str(checkout)], capture_output=True
            )


def run_results(run: Run) -> dict:
    def total(name: str) -> int:
        return sum(getattr(a, name) for a in run.attempts)

    def mean(values: list) -> float | None:
        present = [v for v in values if v is not None]
        return statistics.fmean(present) if present else None

    used = [a for a in run.attempts if a.input_tokens or a.output_tokens]
    priced = not any(a.cost is None for a in used)
    return {
        "agent": run.agent,
        "version": run.version,
        "model": run.model,
        "tasks": len(run.by_task()),
        "attempts": len(run.attempts),
        "success": success(run),
        "tokens_per_solved": tokens_per_solved(run),
        "input_tokens": total("input_tokens"),
        "cached_tokens": total("cached_tokens"),
        "output_tokens": total("output_tokens"),
        "cost_usd": sum(a.cost or 0 for a in used) if priced else None,
        "mean_seconds": mean([a.seconds for a in run.attempts]),
        "mean_turns": mean([a.turns for a in run.attempts]),
        "exceptions": sum(1 for a in run.attempts if a.exception),
        "per_task": {
            task.split("/")[-1]: [a.reward for a in attempts]
            for task, attempts in sorted(run.by_task().items())
        },
    }


def results(
    name: str,
    day: str,
    candidate: Run,
    baseline: Run,
    excluded: dict[str, str],
    change: str | None,
) -> dict:
    """Everything summary.md says, for scripts. The ledger and ablation studies read this."""
    mean, low, high, n = paired_difference(candidate, baseline)
    tokens = [tokens_per_solved(r) for r in (candidate, baseline)]
    return {
        "name": name,
        "date": day,
        "change": change,  # what this run tests, for ablations
        "candidate": run_results(candidate),
        "baseline": run_results(baseline),
        "difference": {"mean": mean, "low": low, "high": high, "tasks": n},
        "verdict": verdict(low, high),
        "token_ratio": tokens[0] / tokens[1] if all(tokens) else None,
        "fixed_tokens": fixed_tokens(candidate.version),
        "excluded": excluded,
    }


def redact(folder: Path) -> None:
    """Replace every environment value in copied configurations. Harbor masks keys only partly."""

    def scrub(value):
        if isinstance(value, dict):
            return {
                k: {name: "<redacted>" for name in v}
                if k == "env" and isinstance(v, dict)
                else scrub(v)
                for k, v in value.items()
            }
        if isinstance(value, list):
            return [scrub(item) for item in value]
        return value

    for path in folder.glob("**/*.json"):
        try:
            data = json.loads(path.read_text())
        except ValueError:
            continue
        path.write_text(json.dumps(scrub(data), indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("candidate", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "reports")
    parser.add_argument("--change", help="what this run tests, such as 'compaction on'")
    parser.add_argument(
        "--results-only",
        action="store_true",
        help="write only results.json, into an existing report; summary.md is kept",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="TASK=REASON",
        help="leave out a task whose setup failed for both harnesses",
    )
    args = parser.parse_args()

    excluded = dict(item.split("=", 1) for item in args.exclude)
    candidate = exclude(load(args.candidate), set(excluded))
    baseline = exclude(load(args.baseline), set(excluded))
    if args.results_only:  # the job folders are a report's raw/ copies
        folder = args.candidate.resolve().parent.parent
        day = folder.name[:10]
        data = results(args.name, day, candidate, baseline, excluded, args.change)
        (folder / "results.json").write_text(json.dumps(data, indent=2) + "\n")
        print(f"Written to {folder / 'results.json'}")
        return
    day = date.today().isoformat()
    folder = args.out / f"{day}-{args.name}"
    folder.mkdir(parents=True, exist_ok=True)
    for job in (args.candidate, args.baseline):
        target = folder / "raw" / job.name
        shutil.copytree(job, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.log"))
        redact(target)
    text = summary(candidate, baseline, [args.candidate, args.baseline], excluded)
    (folder / "summary.md").write_text(text)
    data = results(args.name, day, candidate, baseline, excluded, args.change)
    (folder / "results.json").write_text(json.dumps(data, indent=2) + "\n")
    print(text)
    print(f"Written to {folder}")


if __name__ == "__main__":
    main()
