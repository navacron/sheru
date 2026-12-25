#!/bin/bash
set -euo pipefail
cd /app
sed -i 's/RATES\[currency\]/RATES[currency.upper()]/' money.py
