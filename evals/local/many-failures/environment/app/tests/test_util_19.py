from utils import util_19 as m


def test_util_19():
    assert m.strip_prefix('v1.2', 'v') == '1.2'
