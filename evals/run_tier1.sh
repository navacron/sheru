#!/bin/bash
# Tier 1 on a local model: Sheru and Pi, interleaved one round at a time (fairness rule 2).
#   evals/run_tier1.sh NAME [ROUNDS]     e.g. evals/run_tier1.sh qwen 3
# Needs SHERU_BASE_URL_DOCKER (default http://host.docker.internal:8000/v1) and MODEL (default qwen-local).
# Image input is on for both harnesses, since qwen-local accepts images; IMAGES=0 turns it off.
# DATASET=name@version TASKS=FILE runs those tasks of a Harbor dataset instead of evals/local:
#   DATASET=terminal-bench@2.0 TASKS=evals/tier1b-tasks.txt evals/run_tier1.sh 1b 1
set -uo pipefail
cd "$(dirname "$0")/.."
NAME=$1
ROUNDS=${2:-3}
URL=${SHERU_BASE_URL_DOCKER:-http://host.docker.internal:8000/v1}
MODEL=${MODEL:-qwen-local}
IMAGES=${IMAGES:-1}
PI_VERSION=1.12.0  # pinned: npm's "latest" changed during a run once (fairness rule 3)
export LOCAL_KEY=not-needed PYTHONPATH=.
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
for round in $(seq 1 "$ROUNDS"); do
  uv run --group evals harbor run "${source[@]}" -n 1 -q \
    -a evals.harbor_agent:SheruAgent -m "local/$MODEL" --ae SHERU_BASE_URL="$URL" \
    --ae SHERU_IMAGE_INPUT="$IMAGES" \
    -o "evals/jobs/$NAME-sheru" --job-name "round-$round"
  uv run --group evals harbor run "${source[@]}" -n 1 -q \
    -a "$( [ "$IMAGES" = 1 ] && echo evals.pi_agent:PiWithImages || echo pi )" --ak version="$PI_VERSION" -m "openai/$MODEL" --base-url "$URL" --api-format openai_chat_completions \
    --api-key-name LOCAL_KEY --ak context_window=32768 --ak max_output_tokens=4096 \
    -o "evals/jobs/$NAME-pi" --job-name "round-$round"
done
uv run evals/report.py --name "tier${TIER:-1}-$NAME" "evals/jobs/$NAME-sheru" "evals/jobs/$NAME-pi"
