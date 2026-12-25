"""Choose tier 2b's tasks: a seeded sample of terminal-bench@2.0 without 2a's tasks.

    uv run --group evals evals/pick_tasks.py > evals/tier2b-tasks.txt

The seed was fixed before any 2b result existed (fairness rule 4). Rerunning gives the same list.
"""

import random
import subprocess
import tempfile
from pathlib import Path

SEED = 20261225
SIZE = 30


def tasks(dataset: str) -> list[str]:
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(
            ["harbor", "datasets", "download", dataset, "-o", folder, "--overwrite"],
            check=True,
            capture_output=True,
        )
        return sorted(p.parent.name for p in Path(folder).glob("*/*/task.toml"))


def main() -> None:
    studied = set(tasks("terminal-bench-sample@2.0"))  # used in 2a, so not counted again
    pool = [t for t in tasks("terminal-bench@2.0") if t not in studied]
    chosen = sorted(random.Random(SEED).sample(pool, SIZE))
    print(f"# Tier 2b: {SIZE} of the {len(pool)} terminal-bench@2.0 tasks not in 2a's sample.")
    print(f"# Chosen by evals/pick_tasks.py with seed {SEED}, before any 2b run.")
    print("\n".join(chosen))


if __name__ == "__main__":
    main()
