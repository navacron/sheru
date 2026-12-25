from invoice import invoice_line
from money import convert


def test_lowercase_currency_from_the_screenshot():
    assert invoice_line("Support plan", 250, "eur") == "Support plan: €230.00"


def test_any_case_works():
    assert convert(10, "Gbp") == convert(10, "GBP") == 7.9


def test_unknown_currency_still_fails():
    import pytest

    with pytest.raises(KeyError):
        convert(1, "XYZ")
