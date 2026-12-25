from search.paging import page, page_count


def test_pages_cover_every_item_once():
    items = list(range(25))
    pages = [page(items, n) for n in range(1, page_count(items) + 1)]
    assert [x for p in pages for x in p] == items


def test_page_sizes():
    items = list(range(25))
    assert page(items, 1) == list(range(10))
    assert page(items, 2) == list(range(10, 20))
    assert page(items, 3) == list(range(20, 25))
    assert page(items, 2, size=3) == [3, 4, 5]
