#!/bin/bash
# The hidden tests: the visible ones as first written, and the same functions with other
# inputs, so code that special-cases the visible tests still fails. Reward 1 if all pass.
CHECK=$(mktemp -d)
python /tests/make_task.py "$CHECK/visible"
python /tests/make_task.py "$CHECK/hidden" --hidden
mkdir "$CHECK/run" && cp "$CHECK/visible/tests/"*.py "$CHECK/run/"
for f in "$CHECK/hidden/tests/"*.py; do cp "$f" "$CHECK/run/hidden_$(basename "$f")"; done
cd /app
PYTHONPATH=/app python -m pytest -q -p no:cacheprovider "$CHECK/run" -o python_files='*.py' 2>&1 | tail -40
if [ "${PIPESTATUS[0]}" -eq 0 ]; then echo 1 > /logs/verifier/reward.txt; else echo 0 > /logs/verifier/reward.txt; fi
