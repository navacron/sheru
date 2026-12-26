"""Sales by region, without resubmitted orders. Writes report.txt."""

import csv
from decimal import ROUND_HALF_EVEN, Decimal

with open("orders.csv", newline="") as file:
    orders = list(csv.DictReader(file))

# A resubmitted order has the same customer, day and amount as an earlier one.
kept = []
for order in orders:
    duplicate = False
    for earlier in kept:
        if (
            earlier["customer"] == order["customer"]
            and earlier["day"] == order["day"]
            and earlier["amount"] == order["amount"]
        ):
            duplicate = True
            break
    if not duplicate:
        kept.append(order)

totals: dict[str, Decimal] = {}
counts: dict[str, int] = {}
for order in kept:
    region = order["region"]
    totals[region] = totals.get(region, Decimal(0)) + Decimal(order["amount"])
    counts[region] = counts.get(region, 0) + 1

with open("report.txt", "w") as out:
    out.write(f"orders {len(orders)}, resubmitted {len(orders) - len(kept)}\n")
    # Largest total first; ties by region name.
    for region in sorted(totals, key=lambda r: (-totals[r], r)):
        mean = (totals[region] / counts[region]).quantize(Decimal("0.01"), ROUND_HALF_EVEN)
        out.write(f"{region:<8} {counts[region]:>6} {totals[region]:>12} {mean:>8}\n")
