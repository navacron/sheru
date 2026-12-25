import csv
from pathlib import Path

EXPECTED = [
    ('incident-01', '2026-04-13', 'inventory', 'config'),
    ('incident-02', '2026-07-20', 'login', 'capacity'),
    ('incident-03', '2026-05-26', 'reporting', 'capacity'),
    ('incident-04', '2026-08-24', 'billing', 'config'),
    ('incident-05', '2026-03-26', 'billing', 'code'),
    ('incident-06', '2026-07-24', 'login', 'code'),
    ('incident-07', '2026-02-08', 'search', 'config'),
    ('incident-08', '2026-06-25', 'login', 'capacity'),
    ('incident-09', '2026-03-06', 'inventory', 'config'),
    ('incident-10', '2026-12-11', 'reporting', 'config'),
    ('incident-11', '2026-07-09', 'billing', 'code'),
    ('incident-12', '2026-04-16', 'reporting', 'code'),
    ('incident-13', '2026-03-03', 'inventory', 'capacity'),
    ('incident-14', '2026-07-24', 'inventory', 'dependency'),
    ('incident-15', '2026-04-25', 'checkout', 'dependency'),
    ('incident-16', '2026-02-20', 'reporting', 'dependency'),
    ('incident-17', '2026-11-18', 'reporting', 'dependency'),
    ('incident-18', '2026-07-06', 'search', 'dependency'),
    ('incident-19', '2026-11-05', 'login', 'capacity'),
    ('incident-20', '2026-08-20', 'login', 'code'),
    ('incident-21', '2026-05-28', 'login', 'code'),
    ('incident-22', '2026-01-21', 'login', 'dependency'),
    ('incident-23', '2026-08-03', 'billing', 'capacity'),
    ('incident-24', '2026-05-26', 'uploads', 'config'),
]


def rows():
    with Path("incidents.csv").open(newline="") as file:
        return [tuple(cell.strip() for cell in row) for row in csv.reader(file)]


def test_header_and_order():
    found = rows()
    assert found[0] == ("report", "date", "service", "cause")
    assert [r[0] for r in found[1:]] == [e[0] for e in EXPECTED]


def test_dates_and_services():
    assert [r[1:3] for r in rows()[1:]] == [e[1:3] for e in EXPECTED]


def test_causes_at_least_22_of_24():
    right = sum(r[3] == e[3] for r, e in zip(rows()[1:], EXPECTED))
    assert right >= 22, f"{right} of 24 causes right"
