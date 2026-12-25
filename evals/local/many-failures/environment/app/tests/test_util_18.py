from utils import util_18 as m


def test_util_18():
    assert m.chunks([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]
