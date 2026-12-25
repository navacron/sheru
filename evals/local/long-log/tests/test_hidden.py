from pathlib import Path


def test_answer():
    expected = next(
        line.split("[")[1].split("]")[0]
        for line in Path("/app/server.log").read_text().splitlines()
        if " ERROR " in line and "database timeout" in line
    )
    assert Path("/app/answer.txt").read_text().strip() == expected
