from utils import util_10 as m


def test_util_10():
    assert m.unique([3, 1, 3, 2]) == [1, 2, 3]
