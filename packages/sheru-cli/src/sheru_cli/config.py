"""Which model to use, and how to reach it.

Order of precedence: command options, environment variables, the project file, the user file,
defaults. The project file (`.sheru/config.toml`) is read only in a trusted folder, and may only
choose a model and describe models: a repository must not be able to send your key elsewhere.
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
    OpenAIResponsesProvider,
    Provider,
    local_profile,
)

from . import auth, thinking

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
    # From the pricing page on 2026-12-26, for use as an advisor. Cache reads are 0.05 times
    # the input price on these models.
    "anthropic/claude-sonnet-5-5": {
        "context_window": 1_000_000,
        "input_price": 2.0,
        "cache_read_price": 0.10,
        "cache_write_price": 2.50,
        "output_price": 10.0,
    },
    "anthropic/claude-opus-5-5": {
        "context_window": 1_000_000,
        "input_price": 4.0,
        "cache_read_price": 0.20,
        "cache_write_price": 5.0,
        "output_price": 20.0,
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


PROJECT_KEYS = {"model", "models"}
# Prices are left out, so a project cannot hide what a run costs.
PROJECT_MODEL_KEYS = {
    "context_window",
    "max_output_tokens",
    "max_parallel_requests",
    "image_input",
    "extra_body",
    "thinking",
    "thinking_budget",
}
PROJECT_FILE = Path(".sheru/config.toml")


def with_project(config: dict[str, Any], cwd: Path) -> tuple[dict[str, Any], list[str]]:
    """The user's settings with the project file's on top, and the keys it was not allowed."""
    project = load_file(cwd / PROJECT_FILE)
    refused = sorted(set(project) - PROJECT_KEYS)
    merged = dict(config)
    if "model" in project:
        merged["model"] = project["model"]
    models = dict(config.get("models", {}))
    for name, settings in project.get("models", {}).items():
        if not isinstance(settings, dict):
            raise ConfigError(f"{PROJECT_FILE}: models.{name} must be a table")
        refused += [f"models.{name}.{key}" for key in sorted(set(settings) - PROJECT_MODEL_KEYS)]
        allowed = {k: v for k, v in settings.items() if k in PROJECT_MODEL_KEYS}
        models[name] = models.get(name, {}) | allowed
    if models:
        merged["models"] = models
    return merged, refused


def _providers(config: dict[str, Any]) -> dict[str, dict[str, Any]]:
    built_in: dict[str, dict[str, Any]] = {
        name: {"kind": "openai-compat", "base_url": url} for name, url in LOCAL_SERVERS.items()
    }
    # Hosted providers. Each key comes from its environment variable, then from auth.json.
    built_in["anthropic"] = {"kind": "anthropic", "api_key_env": "ANTHROPIC_API_KEY"}
    built_in["openrouter"] = {
        "kind": "openai-compat",
        "base_url": "https://openrouter.ai/api/v1",
        "api_key_env": "OPENROUTER_API_KEY",
        "paid": True,
    }
    built_in["openai"] = {
        "kind": "openai-responses",  # OpenAI's current models call tools only through it
        "base_url": "https://api.openai.com/v1",
        "api_key_env": "OPENAI_API_KEY",
        "paid": True,
    }
    built_in["local"] = {
        "kind": "openai-compat",
        "base_url": os.environ.get("SHERU_BASE_URL", DEFAULT_SERVER),
        "api_key_env": "SHERU_API_KEY",
    }
    return built_in | config.get("providers", {})


def provider_settings(config: dict[str, Any], provider_name: str) -> dict[str, Any]:
    """A provider's table, built in or from the config file."""
    return _providers(config).get(provider_name, {})


def resolve(model_option: str | None, config: dict[str, Any] | None = None) -> Resolved:
    """Turn `provider/name` (or a bare name, meaning the `local` server) into a provider."""
    config = load_file() if config is None else config
    choice = model_option or os.environ.get("SHERU_MODEL") or config.get("model")
    if choice and "/" in choice and choice.split("/", 1)[0] in _providers(config):
        provider_name, model_id = choice.split("/", 1)
    else:
        provider_name, model_id = "local", choice

    settings = _providers(config)[provider_name]
    key = find_key(provider_name, settings)

    match settings.get("kind"):
        case "anthropic":
            provider: Provider = AnthropicProvider(base_url=settings.get("base_url"), api_key=key)
            paid = True
        case "openai-compat":
            if "base_url" not in settings:
                raise ConfigError(f"Provider {provider_name!r} needs a base_url")
            provider = OpenAICompatProvider(settings["base_url"], key)
            paid = bool(settings.get("paid", False))
        case "openai-responses":
            provider = OpenAIResponsesProvider(
                settings.get("base_url", "https://api.openai.com/v1"), key
            )
            paid = bool(settings.get("paid", True))
        case other:
            raise ConfigError(f"Provider {provider_name!r} has unknown kind {other!r}")

    if model_id is None:
        if settings["kind"] == "anthropic":
            raise ConfigError("Name an Anthropic model, for example anthropic/claude-haiku-5-5")
        if settings["kind"] == "openai-responses":
            raise ConfigError(f"Name a model, for example {provider_name}/gpt-5.5")
        return Resolved(provider_name, provider, None, paid)
    return Resolved(provider_name, provider, profile(config, provider_name, model_id, paid), paid)


def find_key(provider_name: str, settings: dict[str, Any]) -> str | None:
    """The provider's key: its environment variable first, then auth.json (spec 10)."""
    key_env = settings.get("api_key_env")
    if key_env and os.environ.get(key_env):
        return os.environ[key_env]
    try:
        key = auth.key_for(provider_name)
    except auth.AuthError as error:
        raise ConfigError(str(error)) from None
    if key:
        return key
    # Local servers rarely need a key, and with none the Anthropic SDK uses `ant auth login`.
    if key_env and provider_name != "local" and settings.get("kind") != "anthropic":
        raise ConfigError(
            f"No key for {provider_name!r}. Run `sheru auth login {provider_name}`, "
            f"or set {key_env}"
        )
    return None


def profile(config: dict[str, Any], provider_name: str, model_id: str, paid: bool) -> ModelProfile:
    settings = dict(config.get("models", {}).get(f"{provider_name}/{model_id}", {}))
    level = settings.pop("thinking", None)  # off, low, medium or high (thinking.py)
    budget = settings.pop("thinking_budget", None)  # tokens, local servers only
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
        model = ModelProfile(id=model_id, **(defaults | settings))
    except ValueError as error:
        raise ConfigError(f"models.{provider_name}/{model_id}: {error}") from error
    kind = thinking.style(_providers(config)[provider_name])
    if level is not None:
        if why := thinking.problem(kind, str(level)):
            raise ConfigError(f"models.{provider_name}/{model_id}: thinking: {why}")
        model = thinking.apply(model, kind, str(level))
    if budget is not None:
        why = (
            "must be a whole number of tokens"
            if not isinstance(budget, int) or isinstance(budget, bool)
            else thinking.budget_problem(kind, model, budget)
        )
        if why:
            raise ConfigError(f"models.{provider_name}/{model_id}: thinking_budget: {why}")
        model = thinking.with_budget(model, budget)
    return model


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


ADVISOR_KEYS = {"model", "max_calls", "max_output_tokens", "confirm"}


@dataclass
class AdvisorSettings:
    """The `[advisor]` table, resolved (spec 10)."""

    resolved: Resolved
    max_calls: int = 3
    max_output_tokens: int = 1_500
    confirm: bool = True  # ask before the first call sends the conversation


def advisor_settings(
    config: dict[str, Any], worker: Resolved, choice: str | None = None
) -> AdvisorSettings | None:
    """The advisor to use, or None. `choice` is --advisor; SHERU_ADVISOR=0 turns it off."""
    if os.environ.get("SHERU_ADVISOR") == "0":
        return None
    table = config.get("advisor", {})
    if not isinstance(table, dict):
        raise ConfigError("advisor must be a table: [advisor]")
    unknown = sorted(set(table) - ADVISOR_KEYS)
    if unknown:
        raise ConfigError(f"[advisor] has unknown keys: {', '.join(unknown)}")
    name = choice or os.environ.get("SHERU_ADVISOR_MODEL") or table.get("model")
    if not name:
        return None
    resolved = resolve(name, config)
    if resolved.model is None:
        raise ConfigError("Name the advisor's model, as provider/name")
    calls, output = table.get("max_calls", 3), table.get("max_output_tokens", 1_500)
    for key, value in (("max_calls", calls), ("max_output_tokens", output)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ConfigError(f"[advisor] {key} must be a whole number above 0")
    # Asking is the default when the conversation would go to another provider.
    confirm = table.get("confirm", resolved.provider_name != worker.provider_name)
    if os.environ.get("SHERU_ADVISOR_CONFIRM") == "0":  # evals: no one is there to answer
        confirm = False
    if not isinstance(confirm, bool):
        raise ConfigError("[advisor] confirm must be true or false")
    return AdvisorSettings(resolved, calls, output, confirm)
