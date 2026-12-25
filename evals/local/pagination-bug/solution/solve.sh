#!/bin/bash
set -euo pipefail
cd /app
python - <<'PY'
from pathlib import Path
p = Path("search/paging.py")
p.write_text(p.read_text().replace("start = (number - 1) * size - 1 if number > 1 else 0", "start = (number - 1) * size"))
PY
