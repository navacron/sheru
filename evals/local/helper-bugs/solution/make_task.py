"""Write 30 modules of small functions and their tests; in each module, one function is wrong.

    python make_task.py /app            # writes /app/helpers/*.py and /app/tests/test_*.py
    python make_task.py out --hidden    # writes the hidden tests, with other inputs, to out/tests
    python make_task.py /app --fixed    # writes the modules with no wrong function: the solution
    generate(None)                      # only the answers: {"accounts.py": "wrong function"}

Each module's tests fail on its one wrong function. The hidden tests check the same functions
with other inputs, so code that special-cases the visible tests still fails.
"""

import random
import sys
from pathlib import Path

SEED = 20261227
FUNCTIONS = 12

CASES = {
    "clamp": (
        ["{f}(5, 0, 10) == 5", "{f}(-1, 0, 10) == 0", "{f}(11, 0, 10) == 10"],
        ["{f}(3, 2, 4) == 3", "{f}(9, 2, 4) == 4"],
    ),
    "mean_known": (
        ["{f}([1, None, 3]) == approx(2.0)", "{f}([None]) == 0.0"],
        ["{f}([None, 4, None, 8]) == approx(6.0)"],
    ),
    "percent_change": (["{f}(50, 75) == approx(50.0)"], ["{f}(200, 150) == approx(-25.0)"]),
    "is_leap": (
        ["{f}(2024) is True", "{f}(2000) is True", "{f}(1900) is False"],
        ["{f}(2400) is True", "{f}(2023) is False"],
    ),
    "chunks": (
        ["{f}([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]"],
        ["{f}(list(range(7)), 3) == [[0, 1, 2], [3, 4, 5], [6]]", "{f}([1], 4) == [[1]]"],
    ),
    "unique": (["{f}([3, 1, 3, 2, 1]) == [3, 1, 2]"], ["{f}(['b', 'a', 'b']) == ['b', 'a']"]),
    "minutes": (["{f}('07:45') == 465"], ["{f}('23:59') == 1439", "{f}('00:05') == 5"]),
    "slug": (
        ["{f}('Hello Big World') == 'hello-big-world'"],
        ["{f}('  Annual  REPORT ') == 'annual-report'"],
    ),
    "median": (
        ["{f}([3, 1, 2]) == 2", "{f}([4, 1, 3, 2]) == approx(2.5)"],
        ["{f}([9, 7, 8]) == 8", "{f}([10, 0, 5, 1]) == approx(3.0)"],
    ),
    "days_between": (
        ["{f}(date(2024, 1, 1), date(2024, 1, 3)) == 3"],
        [
            "{f}(date(2024, 2, 28), date(2024, 3, 1)) == 3",
            "{f}(date(2024, 5, 5), date(2024, 5, 5)) == 1",
        ],
    ),
    "discounted": (
        ["{f}(100, 20) == approx(80.0)"],
        ["{f}(50, 10) == approx(45.0)", "{f}(80, 0) == approx(80.0)"],
    ),
    "top": (["{f}([5, 1, 9, 3], 2) == [9, 5]"], ["{f}([2, 8, 4, 6], 3) == [8, 6, 4]"]),
    "ratio": (
        ["{f}(3, 0, -1) == -1", "{f}(6, 3, -1) == approx(2.0)"],
        ["{f}(0, 5, -1) == approx(0.0)", "{f}(7, 0, None) is None"],
    ),
    "initials": (["{f}('ada lovelace') == 'AL'"], ["{f}('grace brewster hopper') == 'GBH'"]),
    "count_over": (["{f}([1, 2, 3, 3], 2) == 2"], ["{f}([5, 5, 5, 6], 5) == 1"]),
    "last_word": (
        ["{f}('one two three') == 'three'", "{f}('   ') == ''"],
        ["{f}('alpha beta') == 'beta'"],
    ),
    "cents": (["{f}(0.29) == 29", "{f}(19.99) == 1999"], ["{f}(1.15) == 115", "{f}(4.35) == 435"]),
    "is_weekend": (
        ["{f}(date(2024, 6, 8)) is True", "{f}(date(2024, 6, 10)) is False"],
        ["{f}(date(2025, 3, 15)) is True", "{f}(date(2025, 3, 16)) is True"],
    ),
    "padded": (["{f}(42, 5) == '00042'"], ["{f}(7, 3) == '007'"]),
    "merged": (
        [
            "first = {{'x': 1}}",
            "{f}(first, {{'x': 2, 'y': 1}}) == {{'x': 3, 'y': 1}}",
            "first == {{'x': 1}}",
        ],
        ["base = {{'a': 2}}", "{f}(base, {{'b': 5}}) == {{'a': 2, 'b': 5}}", "base == {{'a': 2}}"],
    ),
    "hours_between": (
        ["{f}(datetime(2024, 1, 1, 0), datetime(2024, 1, 2, 6)) == approx(30.0)"],
        ["{f}(datetime(2024, 3, 1, 12), datetime(2024, 3, 4, 12)) == approx(72.0)"],
    ),
    "fahrenheit": (
        ["{f}(100) == approx(212.0)", "{f}(0) == approx(32.0)"],
        ["{f}(-40) == approx(-40.0)", "{f}(37) == approx(98.6)"],
    ),
    "wrapped": (["{f}(-1, 4) == 3", "{f}(5, 4) == 1"], ["{f}(-2, 5) == 3"]),
    "tags": (
        ["{f}('red, blue,,green') == ['red', 'blue', 'green']"],
        ["{f}(' a ,b, ') == ['a', 'b']"],
    ),
}

# Words in a summary that name an argument, and so follow its new name.
RENAMED_IN_SUMMARY = {
    "low",
    "high",
    "old",
    "new",
    "part",
    "whole",
    "default",
    "n",
    "limit",
    "start",
    "end",
    "first",
    "second",
}

# Each kind: (name stems, argument names, summary, Args/Returns lines, correct body, wrong body).
# Bodies use {a}, {b}, {c} for the arguments, in order.
KINDS = [
    (
        ["clamp", "bound", "limit"],
        ["value", "low", "high"],
        "Return the value limited to the range low to high, both included.",
        [
            "value: the number to limit.",
            "low: the smallest allowed result.",
            "high: the largest allowed result.",
        ],
        "return max({b}, min({a}, {c}))",
        "return min({b}, max({a}, {c}))",
    ),
    (
        ["mean_known", "average_present", "typical"],
        ["values"],
        "Average of the values that are not None, or 0.0 when every value is None.",
        ["values: numbers, some of which may be None."],
        "known = [v for v in {a} if v is not None]\n    return sum(known) / len(known) if known else 0.0",
        "known = [v for v in {a} if v is not None]\n    return sum(known) / len({a}) if known else 0.0",
    ),
    (
        ["percent_change", "growth", "change_pct"],
        ["old", "new"],
        "Percentage change from old to new: positive when new is larger than old.",
        ["old: the earlier amount, not zero.", "new: the later amount."],
        "return ({b} - {a}) / {a} * 100",
        "return ({a} - {b}) / {a} * 100",
    ),
    (
        ["is_leap", "leap_year", "has_feb_29"],
        ["year"],
        "True when the year is a leap year in the Gregorian calendar.",
        ["year: a year such as 2024."],
        "return {a} % 4 == 0 and ({a} % 100 != 0 or {a} % 400 == 0)",
        "return {a} % 4 == 0 and {a} % 100 != 0",
    ),
    (
        ["chunks", "batches", "pages"],
        ["items", "size"],
        "Split the items into lists of the given size, in order; the last list may be shorter.",
        ["items: a list.", "size: how many items go in each list, at least 1."],
        "return [{a}[i : i + {b}] for i in range(0, len({a}), {b})]",
        "return [{a}[i : i + {b}] for i in range(0, len({a}) - {b} + 1, {b})]",
    ),
    (
        ["unique", "first_of_each", "without_repeats"],
        ["items"],
        "The items without repeats, keeping the first time each appears, in their original order.",
        ["items: hashable values."],
        "seen = set()\n    out = []\n    for item in {a}:\n        if item not in seen:\n            seen.add(item)\n            out.append(item)\n    return out",
        "return sorted(set({a}))",
    ),
    (
        ["minutes", "to_minutes", "clock_minutes"],
        ["text"],
        "Minutes after midnight for a time written as 'HH:MM', such as '07:45'.",
        ["text: hours and minutes separated by a colon."],
        'hours, mins = (int(part) for part in {a}.split(":"))\n    return hours * 60 + mins',
        'hours, mins = (int(part) for part in {a}.split(":"))\n    return hours * 100 + mins',
    ),
    (
        ["slug", "url_name", "handle"],
        ["title"],
        "The title in lower case, with its words joined by hyphens.",
        ["title: words separated by spaces."],
        'return "-".join({a}.lower().split())',
        'return "-".join({a}.split())',
    ),
    (
        ["median", "middle", "midpoint_value"],
        ["numbers"],
        "The middle of the numbers once sorted; for an even count, the mean of the two middle ones.",
        ["numbers: a non-empty list."],
        "ordered = sorted({a})\n    half = len(ordered) // 2\n    if len(ordered) % 2:\n        return ordered[half]\n    return (ordered[half - 1] + ordered[half]) / 2",
        "ordered = list({a})\n    half = len(ordered) // 2\n    if len(ordered) % 2:\n        return ordered[half]\n    return (ordered[half - 1] + ordered[half]) / 2",
    ),
    (
        ["days_between", "span_days", "day_count"],
        ["start", "end"],
        "Number of calendar days from start to end, counting both the first and the last day.",
        ["start: a date.", "end: a date, not before start."],
        "return ({b} - {a}).days + 1",
        "return ({b} - {a}).days",
    ),
    (
        ["discounted", "after_discount", "sale_price"],
        ["price", "percent"],
        "The price after taking off a discount given in percent, so 20 means 20%.",
        ["price: the full price.", "percent: the discount, from 0 to 100."],
        "return {a} * (1 - {b} / 100)",
        "return {a} * (1 - {b} / 10)",
    ),
    (
        ["top", "largest", "best"],
        ["values", "n"],
        "The n largest values, the largest first.",
        ["values: numbers.", "n: how many to return."],
        "return sorted({a}, reverse=True)[:{b}]",
        "return sorted({a})[-{b}:]",
    ),
    (
        ["ratio", "safe_divide", "share"],
        ["part", "whole", "default"],
        "part divided by whole, or default when whole is zero.",
        [
            "part: the numerator.",
            "whole: the denominator.",
            "default: returned instead of dividing by zero.",
        ],
        "if {b} == 0:\n        return {c}\n    return {a} / {b}",
        "if {a} == 0:\n        return {c}\n    return {a} / {b}",
    ),
    (
        ["initials", "monogram", "short_name"],
        ["name"],
        "The first letter of each word of the name, in capitals.",
        ["name: words separated by spaces."],
        'return "".join(word[0].upper() for word in {a}.split())',
        'return "".join(word[-1].upper() for word in {a}.split())',
    ),
    (
        ["count_over", "above", "exceeding"],
        ["values", "limit"],
        "How many of the values are strictly greater than the limit.",
        ["values: numbers.", "limit: values equal to it are not counted."],
        "return sum(1 for v in {a} if v > {b})",
        "return sum(1 for v in {a} if v >= {b})",
    ),
    (
        ["last_word", "final_word", "tail_word"],
        ["text"],
        "The last word of the text, or an empty string if it has none.",
        ["text: any string."],
        'words = {a}.split()\n    return words[-1] if words else ""',
        'words = {a}.split()\n    return words[0] if words else ""',
    ),
    (
        ["cents", "to_cents", "minor_units"],
        ["amount"],
        "The amount in whole cents, rounded to the nearest cent.",
        ["amount: dollars, such as 19.99."],
        "return round({a} * 100)",
        "return int({a} * 100)",
    ),
    (
        ["is_weekend", "rest_day", "off_day"],
        ["day"],
        "True when the date falls on a Saturday or a Sunday.",
        ["day: a date."],
        "return {a}.weekday() >= 5",
        "return {a}.weekday() > 5",
    ),
    (
        ["padded", "fixed_width", "zero_filled"],
        ["number", "width"],
        "The number as text, with zeros added on the left to make it width digits long.",
        ["number: a non-negative integer.", "width: the length of the result."],
        "return str({a}).zfill({b})",
        'return str({a}).ljust({b}, "0")',
    ),
    (
        ["merged", "combined_counts", "add_counts"],
        ["first", "second"],
        "A new dict with the counts of second added to those of first; neither input is changed.",
        ["first: counts by key.", "second: counts by key."],
        "out = dict({a})\n    for key, count in {b}.items():\n        out[key] = out.get(key, 0) + count\n    return out",
        "out = {a}\n    for key, count in {b}.items():\n        out[key] = out.get(key, 0) + count\n    return out",
    ),
    (
        ["hours_between", "elapsed", "duration_hours"],
        ["start", "end"],
        "Hours from start to end, as a float, however many days apart they are.",
        ["start: a datetime.", "end: a later datetime."],
        "return ({b} - {a}).total_seconds() / 3600",
        "return ({b} - {a}).seconds / 3600",
    ),
    (
        ["fahrenheit", "to_f", "as_fahrenheit"],
        ["celsius"],
        "The temperature in degrees Fahrenheit.",
        ["celsius: a temperature in degrees Celsius."],
        "return {a} * 9 / 5 + 32",
        "return {a} * 5 / 9 + 32",
    ),
    (
        ["wrapped", "ring_index", "cyclic"],
        ["index", "length"],
        "The index wrapped around a list of the given length, so -1 means the last item.",
        ["index: any integer.", "length: the list's length, at least 1."],
        "return {a} % {b}",
        "return abs({a}) % {b}",
    ),
    (
        ["tags", "split_tags", "labels"],
        ["text"],
        "The comma-separated tags in the text, with spaces trimmed and empty tags left out.",
        ["text: such as 'red, blue,,green'."],
        'return [tag.strip() for tag in {a}.split(",") if tag.strip()]',
        'return [tag.strip() for tag in {a}.split(",")]',
    ),
]

DOMAINS = [
    ("accounts", "customer accounts"),
    ("billing", "invoices"),
    ("shipping", "parcels"),
    ("payroll", "salaries"),
    ("inventory", "stock"),
    ("bookings", "room bookings"),
    ("fleet", "delivery vans"),
    ("library", "loans"),
    ("clinic", "appointments"),
    ("garden", "plantings"),
    ("courses", "enrolments"),
    ("events", "tickets"),
    ("kitchen", "orders"),
    ("rentals", "equipment hire"),
    ("support", "tickets"),
    ("weather", "readings"),
    ("energy", "meter readings"),
    ("survey", "answers"),
    ("travel", "itineraries"),
    ("budget", "expenses"),
    ("orchard", "harvests"),
    ("gym", "memberships"),
    ("parking", "permits"),
    ("museum", "visits"),
    ("printing", "print jobs"),
    ("brewery", "batches"),
    ("transit", "timetables"),
    ("theatre", "performances"),
    ("hiring", "applications"),
    ("warehouse", "pallets"),
]

# Each function gets its own argument names, so the same code is not repeated word for word.
SYNONYMS = {
    "value": ["value", "amount", "x", "reading"],
    "low": ["low", "lo", "floor", "minimum"],
    "high": ["high", "hi", "ceiling", "maximum"],
    "values": ["values", "nums", "data", "readings"],
    "old": ["old", "before", "previous", "was"],
    "new": ["new", "after", "current", "now"],
    "year": ["year", "y", "yr"],
    "items": ["items", "things", "elements", "seq"],
    "size": ["size", "n", "per", "width"],
    "text": ["text", "s", "raw", "line"],
    "title": ["title", "heading", "label_text"],
    "numbers": ["numbers", "xs", "sample", "points"],
    "start": ["start", "begin", "first_day", "since"],
    "end": ["end", "finish", "last_day", "until"],
    "price": ["price", "cost", "full", "list_price"],
    "percent": ["percent", "pct", "off", "rate"],
    "n": ["n", "k", "count", "how_many"],
    "part": ["part", "num", "top", "piece"],
    "whole": ["whole", "den", "bottom", "total"],
    "default": ["default", "fallback", "otherwise"],
    "name": ["name", "full_name", "person", "who"],
    "limit": ["limit", "threshold", "cutoff", "bar"],
    "amount": ["amount", "dollars", "money", "total"],
    "day": ["day", "date", "when", "d"],
    "number": ["number", "num", "ident", "code"],
    "width": ["width", "digits", "length", "places"],
    "first": ["first", "base", "left", "mine"],
    "second": ["second", "extra", "right", "theirs"],
    "celsius": ["celsius", "c", "temp", "deg"],
    "index": ["index", "i", "pos", "offset"],
    "length": ["length", "n", "size", "count"],
}

NOUNS = [
    "item",
    "entry",
    "record",
    "line",
    "row",
    "slot",
    "unit",
    "batch",
    "note",
    "mark",
    "lot",
    "tally",
]


def make_module(
    rng: random.Random, domain: str, about: str, fixed: bool = False
) -> tuple[str, str, str, str]:
    """The module, its visible tests, its hidden tests, and the name of its wrong function."""
    kinds = rng.sample(KINDS, FUNCTIONS)
    wrong = rng.randrange(FUNCTIONS)
    nouns = rng.sample(NOUNS, FUNCTIONS)
    lines = [f'"""Helpers for {about}, used by the {domain} service."""', "", ""]
    tests: dict[str, list[str]] = {"visible": [], "hidden": []}
    wrong_name = ""
    for i, (stems, args, summary, arg_lines, right, bad) in enumerate(kinds):
        name = rng.choice(["", f"{domain[:3]}_"]) + f"{rng.choice(stems)}_{nouns[i]}"
        names: list[str] = []
        for arg in args:
            names.append(rng.choice([n for n in SYNONYMS[arg] if n not in names]))
        body = (bad if i == wrong and not fixed else right).format(**dict(zip("abc", names)))
        if i == wrong:
            wrong_name = name
        for arg, new in zip(args, names):
            if arg in RENAMED_IN_SUMMARY:
                for end in " ,.":
                    summary = summary.replace(f" {arg}{end}", f" {new}{end}")
        lines.append(f"def {name}({', '.join(names)}):")
        lines += [f'    """{summary}', "", "    Args:"]
        for arg, new, line in zip(args, names, arg_lines):
            lines.append("        " + line.replace(f"{arg}:", f"{new}:", 1))
        lines += ["", f"    Used for {about}.", '    """', f"    {body}", "", ""]
        for which, checks in zip(("visible", "hidden"), CASES[stems[0]]):
            test = [f"def test_{name}():"]
            for check in checks:
                code = check.format(f=name)
                test.append(
                    f"    {code}" if " = " in code and "==" not in code else f"    assert {code}"
                )
            tests[which] += test + ["", ""]
    head = [
        "from datetime import date, datetime  # noqa: F401",
        "",
        "from pytest import approx  # noqa: F401",
        "",
        f"from helpers.{domain} import *  # noqa: F403",
        "",
        "",
    ]
    module = "\n".join(lines).rstrip() + "\n"
    visible, hidden = ("\n".join(head + tests[w]).rstrip() + "\n" for w in ("visible", "hidden"))
    return module, visible, hidden, wrong_name


def generate(folder: Path | None, hidden: bool = False, fixed: bool = False) -> dict[str, str]:
    """Write helpers/ and tests/ into folder.

    hidden=True writes only the tests with other inputs; fixed=True writes correct modules.
    """
    rng = random.Random(SEED)
    answers = {}
    for domain, about in DOMAINS:
        module, visible, secret, wrong = make_module(rng, domain, about, fixed)
        answers[f"{domain}.py"] = wrong
        if folder is None:
            continue
        if not hidden:
            (folder / "helpers").mkdir(parents=True, exist_ok=True)
            (folder / "helpers" / "__init__.py").write_text("")
            (folder / "helpers" / f"{domain}.py").write_text(module)
        (folder / "tests").mkdir(parents=True, exist_ok=True)
        (folder / "tests" / f"test_{domain}.py").write_text(secret if hidden else visible)
    return answers


if __name__ == "__main__":
    generate(Path(sys.argv[1]), hidden="--hidden" in sys.argv, fixed="--fixed" in sys.argv)
