from pathlib import Path

levels = [line.split()[2] for line in Path("app.log").read_text().splitlines()]
assert Path("answer.txt").read_text().strip() == str(levels.count("ERROR"))
