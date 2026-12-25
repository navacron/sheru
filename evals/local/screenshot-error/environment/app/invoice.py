from money import convert, format_amount, total


def invoice_line(description, usd, currency):
    return f"{description}: {format_amount(convert(usd, currency), currency)}"


def invoice_total(items, currency):
    return format_amount(total(convert(usd, currency) for _, usd in items), currency)
