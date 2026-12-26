from pathlib import Path

levels = [line.split()[2] for line in Path("app.log").read_text().splitlines()]
Path("answer.txt").write_text(f"{levels.count('ERROR')}\n")
