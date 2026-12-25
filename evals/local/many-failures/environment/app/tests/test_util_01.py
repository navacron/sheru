from utils import util_01 as m


def test_util_01():
    assert m.clamp(5, 0, 10) == 5
    assert m.clamp(15, 0, 10) == 10
