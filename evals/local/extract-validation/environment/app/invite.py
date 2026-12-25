import re


def invite(emails):
    return [e for e in emails if re.match(r"^[\w.+-]+@[\w-]+\.[\w.]+$", e)]
