import re


def signup(email, password):
    if not re.match(r"^[\w.+-]+@[\w-]+\.[\w.]+$", email):
        raise ValueError("invalid email")
    if len(password) < 8:
        raise ValueError("password too short")
    return {"email": email}
