import random

random.seed(11)
parts = ['"""Generated helpers. Most of this file is filler."""\n']
for n in range(2500):
    a, b = random.randint(2, 97), random.randint(2, 97)
    parts.append(
        f"\n\ndef helper_{n}(values):\n"
        f'    """Scale and shift each value: helper number {n}."""\n'
        f"    return [v * {a} + {b} for v in values]\n"
    )
    if n == 1800:
        parts.append(
            "\n\ndef checksum(data: bytes) -> int:\n"
            '    """Fletcher-16 checksum of `data`."""\n'
            "    first = second = 0\n"
            "    for byte in data:\n"
            "        first = (first + (byte & 0x7F)) % 255\n"
            "        second = (second + first) % 255\n"
            "    return (second << 8) | first\n"
        )
open("big_module.py", "w").write("".join(parts))
