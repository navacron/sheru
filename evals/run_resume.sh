#!/bin/bash
# M4's second exit criterion on tier 1: Sheru is killed with SIGKILL after AFTER finished tool
# calls (default 3), then `sheru -c` continues the saved session (see harbor_agent.py).
#   evals/run_resume.sh NAME [ROUNDS]     e.g. evals/run_resume.sh m4 3
# Compared with the uninterrupted Sheru runs of run_tier1.sh NAME, on the same commit, so run
# that first. Tasks finished in fewer calls are never killed; the report lists which were.
set -uo pipefail
cd "$(dirname "$0")/.."
NAME=$1
ROUNDS=${2:-3}
AFTER=${AFTER:-3}
URL=${SHERU_BASE_URL_DOCKER:-http://host.docker.internal:8000/v1}
MODEL=${MODEL:-qwen-local}
IMAGES=${IMAGES:-1}
export PYTHONPATH=.
for round in $(seq 1 "$ROUNDS"); do
  uv run --group evals harbor run -p evals/local -n 1 -q \
    -a evals.harbor_agent:SheruAgent -m "local/$MODEL" --ae SHERU_BASE_URL="$URL" \
    --ae SHERU_IMAGE_INPUT="$IMAGES" --ae SHERU_INTERRUPT_AFTER="$AFTER" \
    -o "evals/jobs/$NAME-resume" --job-name "round-$round"
done
uv run evals/report.py --name "resume-$NAME" --change "killed after $AFTER tool calls, then sheru -c" \
  "evals/jobs/$NAME-resume" "evals/jobs/$NAME-sheru"
