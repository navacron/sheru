#!/bin/bash
# Run the hidden tests against /app. The reward is 1 only if every test passes.
cd /app
PYTHONPATH=/app python -m pytest -q -p no:cacheprovider /tests/test_hidden.py -rA
if [ $? -eq 0 ]; then echo 1 > /logs/verifier/reward.txt; else echo 0 > /logs/verifier/reward.txt; fi
