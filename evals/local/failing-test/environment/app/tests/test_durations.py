from durations import parse_duration


def test_simple():
    assert parse_duration("45s") == 45
    assert parse_duration("2h") == 7200


def test_combined():
    assert parse_duration("1h30m") == 5400
    assert parse_duration("90m") == 5400
