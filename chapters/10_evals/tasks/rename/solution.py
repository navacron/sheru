from pathlib import Path

for path in Path(".").glob("*.py"):
    path.write_text(path.read_text().replace("area_sq", "square_area"))
