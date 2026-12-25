#!/bin/bash
set -euo pipefail
cd /app
grep -m1 'ERROR.*database timeout' server.log | sed 's/.*\[\(req-[0-9a-f]*\)\].*/\1/' > answer.txt
