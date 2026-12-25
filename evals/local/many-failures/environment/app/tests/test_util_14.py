from utils import util_14 as m


def test_util_14():
    assert m.safe_get({}, 'a', 7) == 7
