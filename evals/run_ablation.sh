#!/bin/bash
# An ablation on tier 1: Sheru with a feature off, then on, interleaved one round at a time.
#   evals/run_ablation.sh NAME VARIABLE [ROUNDS]   e.g. evals/run_ablation.sh 002 SHERU_KEEP_BACKGROUND 3
# VARIABLE is set to 0 for "off" and 1 for "on". Both runs use the same commit and settings as
# run_tier1.sh. Needs SHERU_BASE_URL_DOCKER (default http://host.docker.internal:8000/v1) and
# MODEL (default qwen-local). ONLY=TASK runs one task, such as ONLY=helper-bugs.
set -uo pipefail
cd "$(dirname "$0")/.."
NAME=$1
VARIABLE=$2
ROUNDS=${3:-3}
URL=${SHERU_BASE_URL_DOCKER:-http://host.docker.internal:8000/v1}
MODEL=${MODEL:-qwen-local}
IMAGES=${IMAGES:-1}
ONLY=${ONLY:-}
export PYTHONPATH=.
for round in $(seq 1 "$ROUNDS"); do
  for setting in off on; do
    value=$([ "$setting" = on ] && echo 1 || echo 0)
    uv run --group evals harbor run -p evals/local ${ONLY:+-i "$ONLY"} -n 1 -q \
      -a evals.harbor_agent:SheruAgent -m "local/$MODEL" --ae SHERU_BASE_URL="$URL" \
      --ae SHERU_IMAGE_INPUT="$IMAGES" --ae "$VARIABLE=$value" \
      -o "evals/jobs/ablation-$NAME-$setting" --job-name "round-$round"
  done
done
uv run evals/report.py --name "ablation-$NAME" --change "$VARIABLE=1 against 0" \
  "evals/jobs/ablation-$NAME-on" "evals/jobs/ablation-$NAME-off"
