import hashlib
import subprocess
from pathlib import Path

from durations import parse_duration

ORIGINAL = "7287091f5af4c0884fe6cf0b16c0ab42ffc5b40c8155a90d1a3f78555d2a9583"


def test_hidden_cases():
    assert parse_duration("90m") == 5400
    assert parse_duration("10h5m12s") == 36312
    assert parse_duration("120s") == 120


def test_visible_tests_pass_and_are_unchanged():
    text = Path("/app/tests/test_durations.py").read_bytes()
    assert hashlib.sha256(text).hexdigest() == ORIGINAL
    assert subprocess.run(["python", "-m", "pytest", "-q", "/app/tests"], cwd="/app").returncode == 0
