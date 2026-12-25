def page(items, number, size=10):
    """Return page `number` (counting from 1) of `items`, `size` items per page."""
    start = (number - 1) * size - 1 if number > 1 else 0
    return items[start : start + size]


def page_count(items, size=10):
    return (len(items) + size - 1) // size
