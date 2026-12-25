import json

import settings


def load(tmp_path, overrides):
    path = tmp_path / "c.json"
    path.write_text(json.dumps(overrides))
    return settings.load_config(path)


def test_nested_sections_merge(tmp_path):
    config = load(tmp_path, {"database": {"host": "db", "pool": {"max": 50}}})
    assert config["database"] == {"host": "db", "port": 5432, "pool": {"min": 1, "max": 50}}
    assert config["cache"] == {"ttl": 300}


def test_plain_values_and_new_keys(tmp_path):
    config = load(tmp_path, {"debug": True, "extra": {"a": 1}, "cache": 5})
    assert config["debug"] is True and config["extra"] == {"a": 1} and config["cache"] == 5


def test_defaults_are_not_changed(tmp_path):
    load(tmp_path, {"database": {"host": "db", "pool": {"max": 50}}})
    assert settings.DEFAULTS["database"] == {"host": "localhost", "port": 5432, "pool": {"min": 1, "max": 10}}
