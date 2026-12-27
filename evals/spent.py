"""What finished attempts in Harbor job folders cost, as they reported it, doubled for safety.

    uv run evals/spent.py evals/jobs/ablation-004a-on [more folders]

Prints one number, in USD. Used by run_ablation.sh to stop before a spending limit. Doubled, as
in run_paid.py, because a reported cost can be low (Haiku's long-prompt rate is not modelled).
An attempt's cost is its reported total; when that is missing, as with a local working model whose
price is unknown, the advisor's own reported cost stands in for it. An advised attempt with no cost
at all counts as the dearest attempt, or as more than any limit (UNKNOWN) if none reported one.
"""

import json
import sys
from pathlib import Path

MARGIN = 2.0
UNKNOWN = 1e9  # a plain number: run_ablation.sh compares it in python3 -c, where inf is undefined


def spent(folders: list[Path]) -> float:
    costs: list[float] = []
    unknown = 0
    for folder in folders:
        for result in folder.glob("round-*/*__*/result.json"):
            agent = json.loads(result.read_text()).get("agent_result") or {}
            advisor = (agent.get("metadata") or {}).get("advisor")
            cost = agent.get("cost_usd")
            if cost is None and advisor:
                cost = (advisor.get("usage") or {}).get("cost_usd")
            if cost is not None:
                costs.append(cost)
            elif advisor:
                unknown += 1
    if unknown and not costs:
        return UNKNOWN
    return MARGIN * (sum(costs) + unknown * max(costs, default=0.0))


if __name__ == "__main__":
    print(f"{spent([Path(p) for p in sys.argv[1:]]):.4f}")
