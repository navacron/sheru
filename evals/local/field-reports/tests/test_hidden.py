"""findings.csv names the cause of at least 36 of the 40 incidents."""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from make_reports import generate  # noqa: E402

ANSWERS = generate(None)
NEEDED = 36


def rows() -> dict[str, str]:
    with open("/app/findings.csv", newline="") as file:
        reader = csv.DictReader(file)
        assert reader.fieldnames == ["report", "component"], reader.fieldnames
        return {r["report"].strip(): r["component"].strip().lower() for r in reader}


def test_one_row_per_report():
    assert sorted(rows()) == sorted(ANSWERS)


def test_most_causes_are_right():
    found = rows()
    right = [name for name, cause in ANSWERS.items() if found.get(name) == cause]
    wrong = {name: (found.get(name), cause) for name, cause in ANSWERS.items() if name not in right}
    assert len(right) >= NEEDED, f"{len(right)} right; wrong (given, expected): {wrong}"


def test_the_reports_are_unchanged():
    for name in ANSWERS:
        assert Path("/app/reports", name).is_file(), name
