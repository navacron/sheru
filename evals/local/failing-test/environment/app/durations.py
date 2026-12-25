import re

UNITS = {"h": 3600, "m": 60, "s": 1}


def parse_duration(text):
    """Turn "1h30m", "45s" or "2h" into seconds."""
    total = 0
    for amount, unit in re.findall(r"(\d)([hms])", text):
        total += int(amount) * UNITS[unit]
    return total
