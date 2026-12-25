import re


def change_email(profile, email):
    if re.match(r"^[\w.+-]+@[\w-]+\.[\w.]+$", email) is None:
        return False
    profile["email"] = email
    return True
