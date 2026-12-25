from .store import get_user


def greet(user_id):
    name = get_user(user_id)
    return f"Hello, {name}!" if name else "Hello, stranger!"
