from money import convert, total


def test_convert_to_euros():
    assert convert(100, "EUR") == 92.0


def test_total():
    assert total([1, 2.5]) == 3.5
