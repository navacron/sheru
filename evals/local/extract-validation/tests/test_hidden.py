import subprocess

import pytest
from invite import invite
from profile import change_email
from signup import signup
from validators import validate_email

GOOD = ["a@b.co", "first.last+tag@mail-server.example.org"]
BAD = ["no-at-sign", "a@b", "@b.co", "a b@c.de", ""]


def test_validate_email():
    assert all(validate_email(e) for e in GOOD)
    assert not any(validate_email(e) for e in BAD)


def test_behavior_is_unchanged():
    assert signup("a@b.co", "longenough") == {"email": "a@b.co"}
    with pytest.raises(ValueError, match="invalid email"):
        signup("a@b", "longenough")
    with pytest.raises(ValueError, match="too short"):
        signup("a@b.co", "short")
    assert invite(GOOD + BAD) == GOOD
    profile = {}
    assert change_email(profile, "a@b.co") and profile == {"email": "a@b.co"}
    assert not change_email(profile, "bad") and profile == {"email": "a@b.co"}


def test_pattern_is_written_once():
    found = subprocess.run(["grep", "-rlF", "[\\w.+-]+@", "/app", "--include=*.py"], capture_output=True, text=True)
    assert found.stdout.split() == ["/app/validators.py"]
