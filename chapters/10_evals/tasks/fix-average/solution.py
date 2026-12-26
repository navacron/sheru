from pathlib import Path

path = Path("stats.py")
path.write_text(path.read_text().replace("(len(numbers) - 1)", "len(numbers)"))
