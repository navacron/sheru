"""auth.json: kept private, keys resolved only when used, and never shown."""

import os
import stat

import pytest
from sheru_cli import auth
from sheru_cli.config import ConfigError, resolve

FAKE = "sk-test-0123456789abcdef"


def test_the_file_is_private_and_whole(tmp_path):
    path = tmp_path / "sheru" / "auth.json"
    auth.set_key("openrouter", FAKE, path)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    assert auth.key_for("openrouter", path) == FAKE
    assert [p.name for p in path.parent.iterdir()] == ["auth.json"]  # no temporary file left


def test_a_file_others_can_read_is_refused(tmp_path):
    path = tmp_path / "auth.json"
    auth.set_key("openai", FAKE, path)
    path.chmod(0o644)
    with pytest.raises(auth.AuthError, match="chmod 600") as error:
        auth.key_for("openai", path)
    assert FAKE not in str(error.value)


def test_keys_can_name_a_variable_or_a_command(tmp_path, monkeypatch):
    path = tmp_path / "auth.json"
    auth.set_key("a", "$SHERU_TEST_KEY", path)
    auth.set_key("b", f"!echo {FAKE}", path)
    auth.set_key("c", "!exit 3", path)
    monkeypatch.setenv("SHERU_TEST_KEY", FAKE)
    assert auth.key_for("a", path) == auth.key_for("b", path) == FAKE
    assert "$SHERU_TEST_KEY" in path.read_text()  # stored as written, never resolved
    with pytest.raises(auth.AuthError, match="exit code 3"):
        auth.key_for("c", path)
    monkeypatch.delenv("SHERU_TEST_KEY")
    with pytest.raises(auth.AuthError, match="SHERU_TEST_KEY is not set"):
        auth.key_for("a", path)


def test_describe_never_shows_the_key():
    shown = [auth.describe({"key": k}) for k in (FAKE, "$OPENAI_API_KEY", "!op read x")]
    assert shown == ["key set", "from $OPENAI_API_KEY", "from a command"]


def test_the_environment_wins_over_the_file(monkeypatch):
    auth.set_key("openrouter", "from-file")
    monkeypatch.setenv("OPENROUTER_API_KEY", "from-env")
    assert resolve("openrouter/some/model", {}).provider._client.api_key == "from-env"
    monkeypatch.delenv("OPENROUTER_API_KEY")
    assert resolve("openrouter/some/model", {}).provider._client.api_key == "from-file"
    assert resolve("openrouter/some/model", {}).paid


def test_openai_uses_the_responses_api(monkeypatch):
    from sheru_ai import OpenAIResponsesProvider

    monkeypatch.setenv("OPENAI_API_KEY", "from-env")
    resolved = resolve("openai/gpt-x", {})
    assert isinstance(resolved.provider, OpenAIResponsesProvider) and resolved.paid


def test_a_missing_key_says_how_to_add_one(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ConfigError, match="sheru auth login openai"):
        resolve("openai/gpt-x", {})
    assert os.environ.get("SHERU_AUTH")  # the fixture keeps the real file out of reach
