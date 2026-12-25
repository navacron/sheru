import json

DEFAULTS = {
    "debug": False,
    "database": {"host": "localhost", "port": 5432, "pool": {"min": 1, "max": 10}},
    "cache": {"ttl": 300},
}


def load_config(path):
    with open(path) as file:
        overrides = json.load(file)
    config = dict(DEFAULTS)
    config.update(overrides)
    return config
