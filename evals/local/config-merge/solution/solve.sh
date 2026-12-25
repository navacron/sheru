#!/bin/bash
set -euo pipefail
cd /app
python - <<'PY'
from pathlib import Path
p = Path("settings.py")
s = p.read_text().replace(
    "    config = dict(DEFAULTS)\n    config.update(overrides)\n    return config\n",
    "    return merge(DEFAULTS, overrides)\n\n\n"
    "def merge(base, overrides):\n"
    "    result = {k: merge(v, {}) if isinstance(v, dict) else v for k, v in base.items()}\n"
    "    for key, value in overrides.items():\n"
    "        if isinstance(value, dict) and isinstance(result.get(key), dict):\n"
    "            result[key] = merge(result[key], value)\n"
    "        else:\n"
    "            result[key] = value\n"
    "    return result\n",
)
p.write_text(s)
PY
