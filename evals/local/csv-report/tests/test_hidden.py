import json
import subprocess
from pathlib import Path

EXPECTED = {"north": 140.76, "south": 80.33, "east": 40.1}


def test_report_was_written():
    assert json.loads(Path("/app/report.json").read_text()) == EXPECTED


def test_report_on_other_data(tmp_path):
    data = tmp_path / "s.csv"
    data.write_text("date,region,amount\nd,x,1.5\nd,y,oops\nd,x,2\n")
    subprocess.run(["python", "/app/report.py", str(data)], cwd=tmp_path, check=True)
    assert json.loads((tmp_path / "report.json").read_text()) == {"x": 3.5}
