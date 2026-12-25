"""Currency helpers."""

RATES = {"USD": 1.0, "EUR": 0.92, "GBP": 0.79, "JPY": 151.3}


def convert(amount, currency):
    """Convert an amount in US dollars to another currency."""
    return round(amount * RATES[currency], 2)


def format_amount(amount, currency):
    symbols = {"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥"}
    return f"{symbols.get(currency.upper(), '')}{amount:,.2f}"


def total(amounts):
    return round(sum(amounts), 2)
