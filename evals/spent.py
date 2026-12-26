"""What finished attempts in Harbor job folders cost, as they reported it, doubled for safety.

    uv run evals/spent.py evals/jobs/ablation-004a-on [more folders]

Prints one number, in USD. Used by run_ablation.sh to stop before a spending limit. Doubled, as
in run_paid.py, because a reported cost can be low (Haiku's long-prompt rate is not modelled).
An attempt that reports no cost while it has an advisor counts as the run's dearest attempt.
"""

import json
import sys
from pathlib import Path

MARGIN = 2.0


def spent(folders: list[Path]) -> float:
    costs: list[float] = []
    unknown = 0
    for folder in folders:
        for result in folder.glob("round-*/*__*/result.json"):
            agent = json.loads(result.read_text()).get("agent_result") or {}
            cost = agent.get("cost_usd")
            advised = bool((agent.get("metadata") or {}).get("advisor"))
            if cost is not None:
                costs.append(cost)
            elif advised:
                unknown += 1
    return MARGIN * (sum(costs) + unknown * max(costs, default=0.0))


if __name__ == "__main__":
    print(f"{spent([Path(p) for p in sys.argv[1:]]):.4f}")
