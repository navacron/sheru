#!/bin/bash
# An ablation on tier 1: Sheru with a feature off, then on, interleaved one round at a time.
#   evals/run_ablation.sh NAME VARIABLE [ROUNDS]   e.g. evals/run_ablation.sh 002 SHERU_KEEP_BACKGROUND 3
# VARIABLE is set to 0 for "off" and 1 for "on". Both runs use the same commit and settings as
# run_tier1.sh. Needs SHERU_BASE_URL_DOCKER (default http://host.docker.internal:8000/v1) and
# MODEL (default qwen-local). ONLY=TASK runs one task, such as ONLY=helper-bugs.
# ADVISOR=provider/name gives both settings that advisor, for VARIABLE=SHERU_ADVISOR (ablation
# 004); its key comes from the host environment. LIMIT=USD stops before a run that could pass it,
# counting what earlier runs reported, doubled (evals/spent.py). DATASET=name@version runs a
# Harbor dataset, such as terminal-bench-sample@2.0, instead of tier 1's local tasks, and
# TASKS=FILE only the tasks listed in it, such as evals/tier1b-tasks.txt.
set -uo pipefail
cd "$(dirname "$0")/.."
NAME=$1
VARIABLE=$2
ROUNDS=${3:-3}
URL=${SHERU_BASE_URL_DOCKER:-http://host.docker.internal:8000/v1}
MODEL=${MODEL:-qwen-local}
IMAGES=${IMAGES:-1}
ONLY=${ONLY:-}
ADVISOR=${ADVISOR:-}
LIMIT=${LIMIT:-}
DATASET=${DATASET:-}
TASKS=${TASKS:-}
source=(-p evals/local)
if [ -n "$DATASET" ]; then
  source=(-d "$DATASET")
  if [ -n "$TASKS" ]; then  # one task name a line; lines starting with # are comments
    # A missing or empty list must stop here: without -i, Harbor runs the whole dataset, and
    # that would spend tasks kept for a later tier.
    [ -r "$TASKS" ] || { echo "Cannot read TASKS=$TASKS" >&2; exit 2; }
    while read -r task || [ -n "$task" ]; do
      [ -n "$task" ] && [ "${task#\#}" = "$task" ] && source+=(-i "$task")
    done < "$TASKS"
    [ "${#source[@]}" -gt 2 ] || { echo "No tasks in TASKS=$TASKS" >&2; exit 2; }
  fi
  # Fetch every task and image once with the nop agent, so the first attempts don't race to
  # fill Harbor's cache or pay for pulling the image inside their time limit.
  uv run --group evals harbor run "${source[@]}" -a nop -n 2 -q -o "$(mktemp -d)" >/dev/null
fi
extra=()
if [ -n "$ADVISOR" ]; then
  extra=(--ae SHERU_ADVISOR_MODEL="$ADVISOR" --ae SHERU_ADVISOR_CONFIRM=0)
fi
last=0
export PYTHONPATH=.
for round in $(seq 1 "$ROUNDS"); do
  for setting in off on; do
    value=$([ "$setting" = on ] && echo 1 || echo 0)
    if [ -n "$LIMIT" ]; then
      # The next run may cost as much as the dearest run so far.
      spent=$(uv run evals/spent.py evals/jobs/ablation-"$NAME"-*)
      if python3 -c "import sys; sys.exit(0 if $spent + $last > $LIMIT else 1)"; then
        echo "Stopping before round $round $setting: \$$spent of \$$LIMIT spent (cautious)"
        break 2
      fi
    fi
    before=$(uv run evals/spent.py evals/jobs/ablation-"$NAME"-*)
    uv run --group evals harbor run "${source[@]}" ${ONLY:+-i "$ONLY"} -n 1 -q \
      -a evals.harbor_agent:SheruAgent -m "local/$MODEL" --ae SHERU_BASE_URL="$URL" \
      --ae SHERU_IMAGE_INPUT="$IMAGES" --ae "$VARIABLE=$value" ${extra[@]+"${extra[@]}"} \
      -o "evals/jobs/ablation-$NAME-$setting" --job-name "round-$round"
    after=$(uv run evals/spent.py evals/jobs/ablation-"$NAME"-*)
    last=$(python3 -c "print(max($last, $after - $before))")
  done
done
uv run evals/report.py --name "ablation-$NAME" --change "$VARIABLE=1 against 0" \
  "evals/jobs/ablation-$NAME-on" "evals/jobs/ablation-$NAME-off"
