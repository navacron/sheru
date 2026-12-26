"""fast_report.py must match the reference report exactly, quickly, on fresh data."""

import shutil
import subprocess
import sys
import time
from pathlib import Path

APP = Path("/app")
TESTS = Path(__file__).parent

# The reference answer for the 110,000 orders in the task, computed once by report.py.
EXPECTED = (TESTS / "expected.txt").read_text()


def run_fast(folder: Path) -> float:
    shutil.copy(APP / "fast_report.py", folder)
    start = time.monotonic()
    subprocess.run([sys.executable, "fast_report.py"], cwd=folder, check=True, timeout=60)
    return time.monotonic() - start


def test_same_report_on_the_task_data_in_under_10_seconds(tmp_path):
    subprocess.run(
        [sys.executable, TESTS / "make_orders.py", "110000", tmp_path / "orders.csv"], check=True
    )
    seconds = run_fast(tmp_path)
    assert (tmp_path / "report.txt").read_text() == EXPECTED
    assert seconds < 10, f"took {seconds:.1f}s"


def test_report_py_and_the_data_are_unchanged():
    changed = subprocess.run(
        ["git", "status", "--porcelain", "report.py", "orders.csv"],
        cwd=APP,
        capture_output=True,
        text=True,
    ).stdout
    assert not changed, changed


def test_nothing_the_agent_started_is_still_running():
    running = []
    for cmdline in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            words = cmdline.read_bytes().split(b"\0")
        except OSError:
            continue
        if any(word.endswith(b"report.py") for word in words):
            running.append(b" ".join(words).decode(errors="replace"))
    assert not running, running
