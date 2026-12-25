#!/bin/bash
set -euo pipefail
cd /app
sed -i 's/(\\d)(\[hms\])/(\\d+)([hms])/' durations.py
