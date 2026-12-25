#!/bin/bash
set -euo pipefail
cd /app
python3 - <<'EOF'
from pathlib import Path
p = Path('utils/util_01.py'); p.write_text(p.read_text().replace('min(x, low)', 'min(x, high)', 1))
p = Path('utils/util_02.py'); p.write_text(p.read_text().replace('len(xs) + 1', 'len(xs)', 1))
p = Path('utils/util_03.py'); p.write_text(p.read_text().replace('== 1', '== 0', 1))
p = Path('utils/util_04.py'); p.write_text(p.read_text().replace('xs[len(xs)]', 'xs[-1]', 1))
p = Path('utils/util_05.py'); p.write_text(p.read_text().replace('p[1]', 'p[0]', 1))
p = Path('utils/util_06.py'); p.write_text(p.read_text().replace("'aeio'", "'aeiou'", 1))
p = Path('utils/util_07.py'); p.write_text(p.read_text().replace('* 9 / 5', '* 5 / 9', 1))
p = Path('utils/util_08.py'); p.write_text(p.read_text().replace('s.split()', 'reversed(s.split())', 1))
p = Path('utils/util_09.py'); p.write_text(p.read_text().replace('part / whole', '100 * part / whole', 1))
p = Path('utils/util_10.py'); p.write_text(p.read_text().replace('sorted(xs)', 'sorted(set(xs))', 1))
p = Path('utils/util_11.py'); p.write_text(p.read_text().replace("s.split(' ')", 's.split()', 1))
p = Path('utils/util_12.py'); p.write_text(p.read_text().replace('range(1, n)', 'range(1, n + 1)', 1))
p = Path('utils/util_13.py'); p.write_text(p.read_text().replace('w.upper()', 'w.capitalize()', 1))
p = Path('utils/util_14.py'); p.write_text(p.read_text().replace('else None', 'else default', 1))
p = Path('utils/util_15.py'); p.write_text(p.read_text().replace('zip(xs, xs)', 'zip(xs, xs[1:])', 1))
p = Path('utils/util_16.py'); p.write_text(p.read_text().replace('m * 6 ', 'm * 60 ', 1))
p = Path('utils/util_17.py'); p.write_text(p.read_text().replace('[-1]', '[0]', 1))
p = Path('utils/util_18.py'); p.write_text(p.read_text().replace('n + 1)]', 'n)]', 1))
p = Path('utils/util_19.py'); p.write_text(p.read_text().replace('len(prefix) - 1', 'len(prefix)', 1))
p = Path('utils/util_20.py'); p.write_text(p.read_text().replace('best = 0', 'best = xs[0]', 1))
EOF
