from big_module import checksum, helper_7


def fletcher16(data):
    first = second = 0
    for byte in data:
        first = (first + byte) % 255
        second = (second + first) % 255
    return (second << 8) | first


def test_checksum():
    for data in [b"", b"abcde", b"abcdef", bytes(range(256)), b"\xff" * 1000]:
        assert checksum(data) == fletcher16(data)


def test_rest_of_the_file_still_works():
    assert len(helper_7([1, 2])) == 2
