"""Which model to use, and how to reach it.

Order of precedence: command options, environment variables, the user file, defaults.
Project files (`.sheru/config.toml`) need folder trust, which arrives in M4.
"""

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sheru_ai import (
    LOCAL_SERVERS,
    AnthropicProvider,
    ModelProfile,
    OpenAICompatProvider,
    Provider,
    local_profile,
)

USER_FILE = Path("~/.config/sheru/config.toml")
DEFAULT_SERVER = LOCAL_SERVERS["ollama"]


# Vendor figures from its model page on 2026-12-25; prices are USD per million tokens. Settings in
# the config file win. Haiku 5.5 charges 5 times these rates for prompts over 100,000 tokens, so
# costs reported for very long prompts are too low.
KNOWN_MODELS: dict[str, dict[str, Any]] = {
    "anthropic/claude-haiku-5-5": {
        "context_window": 1_000_000,
        "max_output_tokens": 128_000,
        "input_price": 0.10,
        "cache_read_price": 0.01,
        "cache_write_price": 0.125,
        "output_price": 0.50,
    },
}


class ConfigError(Exception):
    """Bad options or configuration: exit code 2."""


@dataclass
class Resolved:
    provider_name: str
    provider: Provider
    model: ModelProfile | None  # None: ask the server for its first model
    paid: bool

    @property
    def label(self) -> str:
        return f"{self.provider_name}/{self.model.id}" if self.model else self.provider_name


def load_file(path: Path | None = None) -> dict[str, Any]:
    path = (path or Path(os.environ.get("SHERU_CONFIG", USER_FILE))).expanduser()
    if not path.is_file():
        return {}
    try:
        return tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{path}: {error}") from error


def _providers(config: dict[str, Any]) -> dict[str, dict[str, Any]]:
    built_in: dict[str, dict[str, Any]] = {
        name: {"kind": "openai-compat", "base_url": url} for name, url in LOCAL_SERVERS.items()
    }
    built_in["anthropic"] = {"kind": "anthropic"}
    built_in["local"] = {
        "kind": "openai-compat",
        "base_url": os.environ.get("SHERU_BASE_URL", DEFAULT_SERVER),
        "api_key_env": "SHERU_API_KEY",
    }
    return built_in | config.get("providers", {})


def resolve(model_option: str | None, config: dict[str, Any] | None = None) -> Resolved:
    """Turn `provider/name` (or a bare name, meaning the `local` server) into a provider."""
    config = load_file() if config is None else config
    choice = model_option or os.environ.get("SHERU_MODEL") or config.get("model")
    if choice and "/" in choice and choice.split("/", 1)[0] in _providers(config):
        provider_name, model_id = choice.split("/", 1)
    else:
        provider_name, model_id = "local", choice

    settings = _providers(config)[provider_name]
    key_env = settings.get("api_key_env")
    key = os.environ.get(key_env) if key_env else None
    if key_env and not key and provider_name != "local":
        raise ConfigError(f"Set {key_env} for provider {provider_name!r}")

    match settings.get("kind"):
        case "anthropic":
            provider: Provider = AnthropicProvider(base_url=settings.get("base_url"), api_key=key)
            paid = True
        case "openai-compat":
            if "base_url" not in settings:
                raise ConfigError(f"Provider {provider_name!r} needs a base_url")
            provider = OpenAICompatProvider(settings["base_url"], key)
            paid = bool(settings.get("paid", False))
        case other:
            raise ConfigError(f"Provider {provider_name!r} has unknown kind {other!r}")

    if model_id is None:
        if settings["kind"] == "anthropic":
            raise ConfigError("Name an Anthropic model, for example anthropic/claude-haiku-5-5")
        return Resolved(provider_name, provider, None, paid)
    return Resolved(provider_name, provider, profile(config, provider_name, model_id, paid), paid)


def profile(config: dict[str, Any], provider_name: str, model_id: str, paid: bool) -> ModelProfile:
    settings = config.get("models", {}).get(f"{provider_name}/{model_id}", {})
    if paid:
        defaults: dict[str, Any] = {"context_window": 200_000, "max_output_tokens": 16_384}
        defaults |= KNOWN_MODELS.get(f"{provider_name}/{model_id}", {})
    else:
        defaults = local_profile(model_id).model_dump(exclude={"id"})
    if _providers(config)[provider_name].get("kind") == "anthropic":
        defaults["image_input"] = True  # every Claude model accepts images
    if provider_name == "local" and os.environ.get("SHERU_IMAGE_INPUT") == "1":
        defaults["image_input"] = True
    try:
        return ModelProfile(id=model_id, **(defaults | settings))
    except ValueError as error:
        raise ConfigError(f"models.{provider_name}/{model_id}: {error}") from error


async def with_model(resolved: Resolved, config: dict[str, Any]) -> Resolved:
    """Fill in the server's first model when none was named."""
    if resolved.model is not None:
        return resolved
    assert isinstance(resolved.provider, OpenAICompatProvider)
    names = await resolved.provider.list_models()
    if not names:
        raise ConfigError("The server lists no models. Load one, or pass --model")
    model = profile(config, resolved.provider_name, names[0], resolved.paid)
    return Resolved(resolved.provider_name, resolved.provider, model, resolved.paid)
