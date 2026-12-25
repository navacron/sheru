from . import store


def names(ids):
    return [store.get_user(i) for i in ids if store.get_user(i)]
