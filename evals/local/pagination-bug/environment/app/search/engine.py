from .paging import page


def search(documents, word, number=1):
    hits = [d for d in documents if word in d.lower()]
    return page(hits, number)
