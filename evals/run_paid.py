"""Run Sheru and Pi on a Harbor dataset with a hosted model, within a spending limit.

    uv run --group evals evals/run_paid.py --name 2a-haiku --limit 15 \\
        --dataset terminal-bench-sample@2.0 --model anthropic/claude-haiku-5-5

For each task, Sheru and Pi run at the same time, so a slow provider affects both (fairness
rule 2). Before each task the runner adds up what finished attempts cost, priced pessimistically,
and stops if the next pair could pass the limit. Attempts already running may go slightly over.

The key comes from ANTHROPIC_API_KEY, or from ~/.config/sheru/secrets.env, a file of
`export NAME=value` lines. It is never printed.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PI_VERSION = "1.12.0"  # pinned: npm's "latest" changed during a run once (fairness rule 3)
SECRETS = Path("~/.config/sheru/secrets.env").expanduser()

# The highest rates Haiku 5.5 can charge (prompts over 100,000 tokens), in USD per million
# tokens. Harbor does not separate cache writes from other uncached input, so all uncached input
# is priced as a cache write, the dearest kind.
WORST_CASE = {"uncached": 0.625, "cached": 0.05, "output": 2.50}


def load_secrets() -> None:
    if os.environ.get("ANTHROPIC_API_KEY") or not SECRETS.is_file():
        return
    for line in SECRETS.read_text().splitlines():
        line = line.strip().removeprefix("export ").strip()
        if "=" in line and not line.startswith("#"):
            name, value = line.split("=", 1)
            os.environ.setdefault(name.strip(), value.strip().strip("'\""))


def tasks_in(dataset: str) -> list[str]:
    folder = ROOT / "evals/jobs/datasets"
    subprocess.run(
        ["harbor", "datasets", "download", dataset, "-o", str(folder), "--overwrite"],
        check=True,
        capture_output=True,
    )
    found = sorted(p.parent.name for p in folder.glob("*/*/task.toml"))
    if not found:
        raise SystemExit(f"No tasks found for {dataset}")
    return found


def warm(dataset: str, env: dict[str, str]) -> None:
    """Fetch every task and image once with the `nop` agent, which costs nothing.

    Otherwise the two harnesses race to fill Harbor's task cache (one crashed that way), and the
    first to start also pays for pulling the image inside its attempt.
    """
    print("Fetching tasks and images with the nop agent", flush=True)
    folder = ROOT / "evals/jobs/warm"
    subprocess.run(
        ["harbor", "run", "-d", dataset, "-a", "nop", "-n", "2", "-q", "-o", str(folder)],
        cwd=ROOT,
        env=env,
        check=True,
        stdout=subprocess.DEVNULL,
    )


def worst_case_cost(job: Path) -> float:
    total = 0.0
    for path in job.glob("**/result.json"):
        data = json.loads(path.read_text())
        usage = data.get("agent_result") or {}
        if "task_name" not in data:
            continue
        cached = usage.get("n_cache_tokens") or 0
        uncached = (usage.get("n_input_tokens") or 0) - cached
        output = usage.get("n_output_tokens") or 0
        total += (
            uncached * WORST_CASE["uncached"]
            + cached * WORST_CASE["cached"]
            + output * WORST_CASE["output"]
        ) / 1_000_000
    return total


def command(harness: str, args: argparse.Namespace, task: str) -> list[str]:
    common = ["harbor", "run", "-d", args.dataset, "-i", task, "-n", "1", "-q", "-m", args.model]
    out = ["-o", str(ROOT / f"evals/jobs/{args.name}-{harness}"), "--job-name", task]
    # Both agents read the key from the environment, so it is never on a command line.
    if harness == "sheru":
        return [*common, "-a", "evals.harbor_agent:SheruAgent", *out]
    return [*common, "-a", "pi", "--ak", f"version={PI_VERSION}", *out]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--name", required=True)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--limit", type=float, required=True, help="USD, as approved")
    args = parser.parse_args()

    load_secrets()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(f"Set ANTHROPIC_API_KEY, or put it in {SECRETS}", file=sys.stderr)
        return 2
    env = os.environ | {"PYTHONPATH": str(ROOT)}
    tasks = tasks_in(args.dataset)
    warm(args.dataset, env)
    jobs = [ROOT / f"evals/jobs/{args.name}-{h}" for h in ("sheru", "pi")]
    # Money spent by earlier, stopped runs with this name still counts against the limit.
    jobs += sorted((ROOT / "evals/jobs/aborted").glob(f"{args.name}-*"))
    largest_pair = 0.0
    for task in tasks:
        spent = sum(worst_case_cost(job) for job in jobs)
        if spent + largest_pair > args.limit:
            print(f"Stopping before {task}: ${spent:.2f} spent (worst case) of ${args.limit:.2f}")
            break
        print(f"{task}: starting. ${spent:.2f} spent so far (worst case)", flush=True)
        running = [
            subprocess.Popen(command(h, args, task), cwd=ROOT, env=env, stdout=subprocess.DEVNULL)
            for h in ("sheru", "pi")
        ]
        for process in running:
            process.wait()
        largest_pair = max(largest_pair, sum(worst_case_cost(j) for j in jobs) - spent)
    spent = sum(worst_case_cost(job) for job in jobs)
    print(f"Done. ${spent:.2f} spent at worst-case prices")
    return 0


if __name__ == "__main__":
    sys.exit(main())
