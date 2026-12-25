#!/bin/bash
set -euo pipefail
cd /app
grep -rl get_user accounts | xargs sed -i 's/get_user/fetch_user/g'
