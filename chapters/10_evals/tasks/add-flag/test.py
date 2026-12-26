import subprocess
import sys


def greet(*words):
    run = subprocess.run([sys.executable, "greet.py", *words], capture_output=True, text=True)
    return run.stdout.strip()


assert greet("Ada") == "Hello, Ada!"
assert greet("Ada", "--shout") == "HELLO, ADA!"
assert greet("--shout", "Ada") == "HELLO, ADA!"
