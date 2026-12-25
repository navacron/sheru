#!/bin/bash
set -euo pipefail
cd /app
sed -i 's/(first + (byte \& 0x7F)) % 255/(first + byte) % 255/' big_module.py
