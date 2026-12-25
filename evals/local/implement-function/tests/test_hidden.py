from text import slugify


def test_examples():
    assert slugify("Hello, World!") == "hello-world"
    assert slugify("Café au lait") == "cafe-au-lait"
    assert slugify("  --Already--sluggy--  ") == "already-sluggy"
    assert slugify("Python 3.12 is out") == "python-3-12-is-out"
    assert slugify("Ünïcödé") == "unicode"
    assert slugify("!!!") == ""
