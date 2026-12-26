"""Write orders.csv: N orders, about 8% of them resubmitted copies of an earlier one."""

import csv
import random
import sys

REGIONS = ["North", "South", "East", "West", "Central", "Islands"]


def main(n: int, path: str) -> None:
    rng = random.Random(42)
    customers = [f"C{i:05d}" for i in range(n // 3)]
    rows: list[tuple[str, str, str, str]] = []
    with open(path, "w", newline="") as file:
        out = csv.writer(file)
        out.writerow(["order_id", "customer", "region", "day", "amount"])
        for i in range(n):
            customer = rng.choice(customers)
            region = REGIONS[int(customer[1:]) % len(REGIONS)]
            day = f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
            amount = f"{rng.randint(100, 50000) / 100:.2f}"
            if i > 10 and rng.random() < 0.08:
                customer, region, day, amount = rows[rng.randrange(len(rows))]
            rows.append((customer, region, day, amount))
            out.writerow([f"O{i:06d}", customer, region, day, amount])


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2])
