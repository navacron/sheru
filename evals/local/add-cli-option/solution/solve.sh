#!/bin/bash
set -euo pipefail
cd /app
cat >> textstats.py <<'PY'


def count_lines(text):
    return len(text.splitlines())
PY
python - <<'PY'
from pathlib import Path
p = Path("wc.py")
s = p.read_text()
s = s.replace("from textstats import count_words", "from textstats import count_lines, count_words")
s = s.replace('    parser.add_argument("path")\n', '    parser.add_argument("path")\n    parser.add_argument("--lines", action="store_true")\n')
s = s.replace("        print(count_words(file.read()))", "        text = file.read()\n        print(count_lines(text) if args.lines else count_words(text))")
p.write_text(s)
PY
