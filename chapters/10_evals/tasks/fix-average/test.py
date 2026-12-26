import sys

sys.path.insert(0, ".")
from stats import average  # noqa: E402

assert average([2, 4]) == 3
assert average([1, 2, 3, 4]) == 2.5
assert average([7]) == 7
