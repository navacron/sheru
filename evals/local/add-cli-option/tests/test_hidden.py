import subprocess

from textstats import count_lines, count_words


def run(*args):
    return subprocess.run(["python", "/app/wc.py", *args], capture_output=True, text=True).stdout.strip()


def test_library(tmp_path):
    assert count_lines("a\nb\nc\n") == 3
    assert count_lines("a\nb") == 2
    assert count_lines("") == 0
    assert count_words("one two") == 2


def test_command_line(tmp_path):
    path = tmp_path / "f.txt"
    path.write_text("one two\nthree\nfour five six\n")
    assert run(str(path)) == "6"
    assert run("--lines", str(path)) == "3"
