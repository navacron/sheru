import subprocess
import sys
from pathlib import Path

for path in Path(".").glob("*.py"):
    assert "area_sq" not in path.read_text(), f"{path} still says area_sq"
run = subprocess.run([sys.executable, "report.py"], capture_output=True, text=True)
assert run.stdout == "Square: 9\nRectangle: 10\n", run.stdout + run.stderr
