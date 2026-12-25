import hashlib
from pathlib import Path

from utils import util_01
from utils import util_02
from utils import util_03
from utils import util_04
from utils import util_05
from utils import util_06
from utils import util_07
from utils import util_08
from utils import util_09
from utils import util_10
from utils import util_11
from utils import util_12
from utils import util_13
from utils import util_14
from utils import util_15
from utils import util_16
from utils import util_17
from utils import util_18
from utils import util_19
from utils import util_20


def test_every_function():
    assert util_01.clamp(5, 0, 10) == 5
    assert util_01.clamp(15, 0, 10) == 10
    assert util_02.average([2, 4]) == 3
    assert util_03.is_even(4)
    assert not util_03.is_even(3)
    assert util_04.last([1, 2, 3]) == 3
    assert util_05.initials('Ada Lovelace') == 'AL'
    assert util_06.count_vowels('Umbrella') == 3
    assert util_07.celsius(212) == 100
    assert util_08.reverse_words('one two three') == 'three two one'
    assert util_09.percent(1, 4) == 25.0
    assert util_10.unique([3, 1, 3, 2]) == [1, 2, 3]
    assert util_11.word_count('  two   words ') == 2
    assert util_12.factorial(5) == 120
    assert util_13.capitalize_words('hello big world') == 'Hello Big World'
    assert util_14.safe_get({}, 'a', 7) == 7
    assert util_15.pairs([1, 2, 3]) == [(1, 2), (2, 3)]
    assert util_16.seconds(1, 2, 3) == 3723
    assert util_17.first_word('alpha beta') == 'alpha'
    assert util_18.chunks([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]
    assert util_19.strip_prefix('v1.2', 'v') == '1.2'
    assert util_20.maximum([-5, -2, -9]) == -2


def test_tests_unchanged():
    digest = hashlib.sha256()
    for path in sorted(Path('tests').glob('test_*.py')):
        digest.update(path.read_bytes())
    assert digest.hexdigest() == '300db28577e19d8e11a068523a777aa2ecc770407108b0f5700b7bcee7e3d98d'
