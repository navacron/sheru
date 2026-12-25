#!/bin/bash
set -euo pipefail
cd /app
cat > validators.py <<'PY'
import re

EMAIL = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.]+$")


def validate_email(address):
    return EMAIL.match(address) is not None
PY
python - <<'PY'
from pathlib import Path
pattern = 'r"^[\\w.+-]+@[\\w-]+\\.[\\w.]+$"'
for name, old, new in [
    ("signup.py", "not re.match(" + pattern + ", email)", "not validate_email(email)"),
    ("invite.py", "re.match(" + pattern + ", e)", "validate_email(e)"),
    ("profile.py", "re.match(" + pattern + ", email) is None", "not validate_email(email)"),
]:
    p = Path(name)
    p.write_text(p.read_text().replace("import re\n", "from validators import validate_email\n").replace(old, new))
PY
