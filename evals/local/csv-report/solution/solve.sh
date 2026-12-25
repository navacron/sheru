#!/bin/bash
set -euo pipefail
cd /app
cat > report.py <<'PY'
import csv
import json
import sys

totals = {}
with open(sys.argv[1]) as file:
    for row in csv.DictReader(file):
        try:
            amount = float(row["amount"])
        except ValueError:
            continue
        totals[row["region"]] = totals.get(row["region"], 0) + amount
with open("report.json", "w") as file:
    json.dump({region: round(total, 2) for region, total in totals.items()}, file)
PY
python report.py sales.csv
