"""API keys, kept apart from config.toml (spec 10).

The config file gets copied into dotfile repositories and pasted into bug reports; a key must not
go with it. So keys live in ~/.config/sheru/auth.json, which only you can read:

    {"openrouter": {"type": "api_key", "key": "sk-or-..."},
     "anthropic": {"type": "api_key", "key": "$ANTHROPIC_API_KEY"},
     "openai": {"type": "api_key", "key": "!security find-generic-password -ws sheru-openai"}}

A key is the key itself, `$NAME` for an environment variable, or `!command`, whose output is the
key (for the macOS keychain or a password manager). Pi stores keys the same way.
"""

import json
import os
import stat
import subprocess
import tempfile
from pathlib import Path
from typing import Any

AUTH_FILE = Path("~/.config/sheru/auth.json")
COMMAND_TIMEOUT = 15  # seconds, for a `!command` key


class AuthError(Exception):
    """auth.json is unreadable, unsafe, or a key could not be found. The message has no key."""


def auth_path() -> Path:
    return Path(os.environ.get("SHERU_AUTH", AUTH_FILE)).expanduser()


def load(path: Path | None = None) -> dict[str, dict[str, Any]]:
    path = path or auth_path()
    if not path.is_file():
        return {}
    mode = path.stat().st_mode
    if mode & (stat.S_IRWXG | stat.S_IRWXO):
        # As ssh does with a private key: a file others can read is refused, not used.
        raise AuthError(f"{path} can be read by other users. Run: chmod 600 {path}")
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as error:
        raise AuthError(f"{path} is not valid JSON (line {error.lineno})") from None
    if not isinstance(data, dict):
        raise AuthError(f"{path} must hold one object, by provider name")
    return data


def save(data: dict[str, dict[str, Any]], path: Path | None = None) -> None:
    """Write the whole file. It is never readable by others, not even while being written."""
    path = path or auth_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    # mkstemp creates the file with mode 0600; renaming it over the old file is atomic.
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".auth-", suffix=".json")
    try:
        with os.fdopen(handle, "w") as file:
            json.dump(data, file, indent=2)
            file.write("\n")
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def set_key(provider: str, key: str, path: Path | None = None) -> None:
    data = load(path)
    data[provider] = {"type": "api_key", "key": key}
    save(data, path)


def remove(provider: str, path: Path | None = None) -> bool:
    data = load(path)
    if provider not in data:
        return False
    del data[provider]
    save(data, path)
    return True


def resolve_value(value: str, what: str) -> str:
    """The key that `value` stands for. Errors name `what`, never the key."""
    if value.startswith("$"):
        found = os.environ.get(value[1:])
        if not found:
            raise AuthError(f"{what}: the environment variable {value[1:]} is not set")
        return found
    if value.startswith("!"):
        try:
            done = subprocess.run(
                value[1:], shell=True, capture_output=True, text=True, timeout=COMMAND_TIMEOUT
            )
        except subprocess.TimeoutExpired:
            raise AuthError(f"{what}: its command took over {COMMAND_TIMEOUT} s") from None
        if done.returncode != 0 or not done.stdout.strip():
            raise AuthError(f"{what}: its command failed (exit code {done.returncode})")
        return done.stdout.strip()
    return value


def key_for(provider: str, path: Path | None = None) -> str | None:
    entry = load(path).get(provider)
    if not entry:
        return None
    if entry.get("type") != "api_key" or not isinstance(entry.get("key"), str):
        raise AuthError(f'auth.json: {provider} needs "type": "api_key" and a "key"')
    return resolve_value(entry["key"], f"The key for {provider}")


def describe(entry: dict[str, Any]) -> str:
    """How a key is stored, for `sheru auth list`. Never any part of the key."""
    key = entry.get("key", "")
    if not isinstance(key, str) or not key:
        return "no key"
    if key.startswith("$"):
        return f"from ${key[1:]}"
    if key.startswith("!"):
        return "from a command"
    return "key set"
