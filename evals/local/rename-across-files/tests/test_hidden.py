import subprocess

import accounts
from accounts.greeting import greet
from accounts.report import names
from accounts.store import fetch_user


def test_new_name_works_everywhere():
    assert fetch_user(1) == "ada"
    assert accounts.fetch_user(2) == "grace"
    assert greet(2) == "Hello, grace!"
    assert greet(9) == "Hello, stranger!"
    assert names([1, 9, 2]) == ["ada", "grace"]


def test_old_name_is_gone():
    found = subprocess.run(["grep", "-rn", "get_user", "/app/accounts"], capture_output=True, text=True)
    assert found.stdout == ""
