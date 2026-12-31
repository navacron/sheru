"""Setup: choose a model, and optionally an advisor, without editing a file (spec 10).

It runs by itself the first time Sheru starts with no model, and again from `/setup` in a chat.

Settings go to config.toml and keys to auth.json, each through the functions that read them.
Every question goes through `Prompts`, so tests can answer them.
"""

import getpass
import json
import os
import re
import shutil
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sheru_ai import LOCAL_SERVERS

from . import auth
from .config import USER_FILE, load_file
from .signin import SignInError, sign_in_openrouter

LOCAL_CHOICES = {
    "Ollama": LOCAL_SERVERS["ollama"],
    "LM Studio": LOCAL_SERVERS["lmstudio"],
    "mlx_lm.server": LOCAL_SERVERS["mlx"],
    "llama-server or vLLM": "http://localhost:8000/v1",
}
ANTHROPIC_MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
# OpenRouter names that start with ~ always go to the newest model of that family.
OPENROUTER_MODELS = ["~anthropic/claude-opus-latest", "~openai/gpt-astra-latest"]
KEY_VARIABLES = {
    "openrouter": "OPENROUTER_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
}


@dataclass
class Prompts:
    ask: Callable[[str], str] = input
    secret: Callable[[str], str] = getpass.getpass  # does not echo what is typed
    say: Callable[[str], None] = print


@dataclass
class Choice:
    """A model chosen in setup, and what must be written for it."""

    name: str  # provider/model, as config.toml names it
    provider_table: dict[str, Any] | None = None  # for [providers.X], when it is not built in
    model_table: dict[str, Any] = field(default_factory=dict)  # for [models."provider/model"]
    key: tuple[str, str] | None = None  # (provider, value) for auth.json
    paid: bool = True


# Fields in which some servers report the context length they were started with, such as
# vLLM's max_model_len. Not llama-server's n_ctx_train: that is what the model was trained on.
WINDOW_FIELDS = ("context_length", "max_model_len")


@dataclass(frozen=True)
class Listed:
    """What a local server says about one of its models."""

    window: int | None = None  # the context length it was started with
    images: bool = False  # the server says the model accepts images


def sees_images(entry: dict[str, Any]) -> bool:
    """Servers say it in different ways: `vision: true`, or "image" among the input
    modalities. Saying nothing means no."""
    modalities = entry.get("input_modalities") or entry.get("modalities") or []
    return entry.get("vision") is True or (isinstance(modalities, list) and "image" in modalities)


def probe(url: str, timeout: float = 1.0, key: str | None = None) -> dict[str, Listed] | None:
    """The models a server lists, each with what the server says about it, or None if
    nothing answers at `url`. `key` is sent for servers that need one."""
    request = urllib.request.Request(f"{url.rstrip('/')}/models")
    if key:
        request.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read())
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None
    models: dict[str, Listed] = {}
    for entry in data.get("data", []) if isinstance(data, dict) else []:
        if isinstance(entry, dict) and isinstance(entry.get("id"), str):
            sizes = [entry.get(field) for field in WINDOW_FIELDS]
            window = next((n for n in sizes if isinstance(n, int) and n > 0), None)
            models[entry["id"]] = Listed(window, sees_images(entry))
    return models


def pick(prompts: Prompts, question: str, options: list[str], default: int = 1) -> int:
    """A numbered choice. Returns the index, from 0."""
    prompts.say(question)
    for number, option in enumerate(options, 1):
        prompts.say(f"  {number}. {option}")
    while True:
        answer = prompts.ask(f"Choose 1-{len(options)} [{default}]: ").strip() or str(default)
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return int(answer) - 1
        prompts.say("Type one of the numbers.")


def typed(prompts: Prompts, question: str, default: str = "") -> str:
    while True:
        shown = f" [{default}]" if default else ""
        answer = prompts.ask(f"{question}{shown}: ").strip() or default
        if answer:
            return answer


def key_value(
    prompts: Prompts, provider: str, sign_in: Callable[..., str] | None = None
) -> str | None:
    """How to store this provider's key, as auth.json writes it. None: nothing to store."""
    variable = (
        KEY_VARIABLES.get(provider) or f"{re.sub(r'[^A-Z0-9]', '_', provider.upper())}_API_KEY"
    )
    if os.environ.get(variable):
        prompts.say(f"{variable} is set, so Sheru will use it. Nothing is stored.")
        return None
    options = ["Paste the key", f"Read it from an environment variable, such as {variable}"]
    options.append("Run a command that prints it (macOS keychain, a password manager)")
    if sign_in:
        options.insert(0, "Sign in in the browser, which makes a key for Sheru")
    chosen = options[pick(prompts, f"How should Sheru get your {provider} key?", options)]
    if chosen.startswith("Sign in"):
        assert sign_in is not None
        return sign_in(prompts.say)
    if chosen.startswith("Paste"):
        while True:
            key = prompts.secret("Key (it is not shown as you type): ").strip()
            if key:
                return key
    if chosen.startswith("Read"):
        name = typed(prompts, "Variable name", variable).lstrip("$")
        if not os.environ.get(name):
            prompts.say(f"{name} is not set now. Set it before you start Sheru.")
        return f"${name}"
    command = typed(prompts, "Command")
    return f"!{command}"


def choose_model(
    prompts: Prompts,
    question: str,
    probe: Callable[[str], dict[str, Listed] | list[str] | None] = probe,
    sign_in: Callable[..., str] = sign_in_openrouter,
    which: Callable[[str], str | None] = shutil.which,
) -> Choice:
    kinds = [
        "A local server, such as Ollama or LM Studio: free, and nothing leaves this computer",
        "OpenRouter: many models from many vendors, paid per token",
        "Anthropic: Claude models, paid per token",
        "OpenAI: paid per token",
    ]
    kind = pick(prompts, question, kinds)
    if kind == 0:
        return choose_local(prompts, probe)
    if kind == 1:
        key = key_value(prompts, "openrouter", sign_in)
        options = [*OPENROUTER_MODELS, "Another model, as openrouter.ai/models lists it"]
        options.append(FULL_LIST)
        prompts.say("Names that start with ~ always use the newest model of that family.")
        index = pick(prompts, "Which model?", options)
        if index < len(OPENROUTER_MODELS):
            model = OPENROUTER_MODELS[index]
        elif options[index] == FULL_LIST and (chosen := from_list(prompts, "openrouter", key)):
            return chosen
        else:
            model = typed(prompts, "Model, such as vendor/name", OPENROUTER_MODELS[0])
        return Choice(f"openrouter/{model}", key=("openrouter", key) if key else None)
    if kind == 2:
        key = anthropic_key(prompts, which)
        options = [*ANTHROPIC_MODELS, "Another model", FULL_LIST]
        index = pick(prompts, "Which Claude model?", options)
        if options[index] == FULL_LIST and (chosen := from_list(prompts, "anthropic", key)):
            return chosen
        known = index < len(ANTHROPIC_MODELS)
        model = ANTHROPIC_MODELS[index] if known else typed(prompts, "Model")
        return Choice(f"anthropic/{model}", key=("anthropic", key) if key else None)
    key = key_value(prompts, "openai")
    model = typed(prompts, "Model, as OpenAI names it")
    return Choice(f"openai/{model}", key=("openai", key) if key else None)


FULL_LIST = "Choose from every model it offers"


def from_list(prompts: Prompts, provider: str, key: str | None) -> Choice | None:
    """A model from the provider's own list. None if it could not be listed: type one instead."""
    from . import catalog
    from .config import _providers, find_key

    settings = _providers(load_file(config_path()))[provider]
    try:
        actual = auth.resolve_value(key, provider) if key else find_key(provider, settings)
    except Exception:
        actual = None
    models = catalog.list_provider(provider, settings, actual)
    if not models:
        prompts.say(f"Could not list {provider}'s models. Type a name instead.")
        return None
    chosen = catalog.choose(prompts, catalog.Listing(models))
    if chosen is None:
        return None
    return Choice(chosen.name, model_table=chosen.settings(), key=(provider, key) if key else None)


def anthropic_key(
    prompts: Prompts, which: Callable[[str], str | None] = shutil.which
) -> str | None:
    """How Sheru gets at Claude: a key, or the `ant` command's sign-in, which stores nothing."""
    if not os.environ.get("ANTHROPIC_API_KEY") and which("ant"):
        ways = ["Use an API key", "Use `ant auth login`: your Console account, no key"]
        if pick(prompts, "The `ant` command is installed.", ways) == 1:
            prompts.say("Run `ant auth login` yourself, if you have not. Sheru stores nothing.")
            return None
    return key_value(prompts, "anthropic")


def add_server(prompts: Prompts, probe: Callable[..., dict[str, Listed] | None] = probe) -> str:
    """/login for a server at an address. Returns the provider's name, as config.toml keeps it."""
    url = typed(prompts, "Address, such as http://localhost:1234/v1 or https://host/v1")
    local = urllib.parse.urlparse(url).hostname in ("localhost", "127.0.0.1", "::1")
    suggested = "server" if local else (urllib.parse.urlparse(url).hostname or "server")
    name = typed(prompts, "A short name for it", suggested.split(".")[0])
    name = re.sub(r"[^a-z0-9-]", "-", name.lower()).strip("-") or "server"
    table: dict[str, Any] = {"kind": "openai-compat", "base_url": url}
    if not local:
        table["paid"] = True  # hosted: Sheru says when requests cost money
    if prompts.ask("Does it need a key? [y/N] ").strip().lower() in ("y", "yes"):
        table["api_key_env"] = (
            KEY_VARIABLES.get(name) or f"{name.upper().replace('-', '_')}_API_KEY"
        )
        if value := key_value(prompts, name):
            auth.set_key(name, value)
    path = config_path()
    config = load_file(path)
    config.setdefault("providers", {})[name] = table
    write_config(config, path)
    listed = probe(url, key=None) if "api_key_env" not in table else None
    if listed is not None:
        prompts.say(f"It answers, with {len(listed)} model(s).")
    prompts.say(f"Saved [providers.{name}] in {path}.")
    return name


def choose_local(
    prompts: Prompts, probe: Callable[[str], dict[str, Listed] | list[str] | None]
) -> Choice:
    prompts.say("Looking for model servers on this computer...")
    found = [(name, url, models) for name, url in LOCAL_CHOICES.items() if (models := probe(url))]
    options = [f"{name} at {url}: {len(models)} model(s)" for name, url, models in found]
    options.append("Another address")
    if not found:
        prompts.say("None answered. Start your server, or type its address.")
    index = pick(prompts, "Which server?", options)
    if index < len(found):
        _, url, models = found[index]
    else:
        url = typed(prompts, "Address, such as http://localhost:8000/v1")
        models = probe(url) or []
        if not models:
            prompts.say(f"Nothing lists models at {url} yet. Sheru will use it when it is up.")
    names = list(models or [])
    if names:
        model = names[pick(prompts, "Which model?", names)]
    else:
        model = typed(prompts, "Model name")
    listed = models.get(model) if isinstance(models, dict) else None
    reported = listed.window if isinstance(listed, Listed) else None
    if reported:
        prompts.say(f"The server says {model} holds {reported} tokens. Press Enter to use that.")
    else:
        prompts.say(
            "This server does not say how much text the model can hold. Give the context "
            "length it was started with, or press Enter for 32768."
        )
    window = typed(prompts, "Context window in tokens", str(reported or 32_768))
    table: dict[str, Any] = {}
    if window.isdigit() and int(window) != 32_768:
        table["context_window"] = int(window)
    if isinstance(listed, Listed) and listed.images:
        table["image_input"] = True
        prompts.say(f"The server says {model} can see images, so Sheru will send it images.")
    provider = {"kind": "openai-compat", "base_url": url}
    return Choice(f"local/{model}", provider_table=provider, model_table=table, paid=False)


# --- Writing ---------------------------------------------------------------------------------


def toml_key(key: str) -> str:
    return key if re.fullmatch(r"[A-Za-z0-9_-]+", key) else json.dumps(key)


def toml_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value)  # a JSON string is a valid TOML basic string
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{toml_key(k)} = {toml_value(v)}" for k, v in value.items()) + "}"
    raise TypeError(f"cannot write {type(value).__name__} to TOML")


def dump_toml(data: dict[str, Any], prefix: str = "") -> str:
    """TOML for the config file: scalars first, then a [table] for each table of tables."""
    lines = [f"{toml_key(k)} = {toml_value(v)}" for k, v in data.items() if not _is_table(v)]
    out = "\n".join(lines)
    for key, value in data.items():
        if not _is_table(value):
            continue
        name = f"{prefix}.{toml_key(key)}" if prefix else toml_key(key)
        inner = dump_toml(value, name)
        if any(not _is_table(v) for v in value.values()):
            inner = f"[{name}]\n{inner}"
        out = f"{out}\n\n{inner}".strip("\n")
    return out + ("\n" if not prefix else "")


def _is_table(value: Any) -> bool:
    return isinstance(value, dict)  # every table gets a [section]; lists stay inline


def merged(
    config: dict[str, Any],
    worker: Choice | None,
    advisor: Choice | None,
    remove_advisor: bool = False,
) -> dict[str, Any]:
    """The user's config with the choices on top. Other settings are kept.

    `worker` None keeps the working model; `advisor` None keeps the advisor, unless
    `remove_advisor`."""
    result = dict(config)
    if worker is not None:
        result["model"] = worker.name
        _add(result, worker)
    if advisor is not None:
        provider = advisor.name.split("/", 1)[0]
        taken = result.get("providers", {}).get(provider)
        if advisor.provider_table and taken and taken != advisor.provider_table:
            # Two local servers: the advisor's gets its own name, or it would replace the other.
            model = advisor.name.split("/", 1)[1]
            advisor = Choice(
                f"local-advisor/{model}",
                advisor.provider_table,
                advisor.model_table,
                advisor.key,
                advisor.paid,
            )
        _add(result, advisor)
        result["advisor"] = {"model": advisor.name, "max_calls": 3} | {
            k: v for k, v in config.get("advisor", {}).items() if k not in ("model",)
        }
    elif remove_advisor:
        rest = {k: v for k, v in config.get("advisor", {}).items() if k != "model"}
        result.pop("advisor", None)
        if rest:  # limits the user set stay, for an advisor added later
            result["advisor"] = rest
    return result


def _add(config: dict[str, Any], choice: Choice) -> None:
    provider = choice.name.split("/", 1)[0]
    if choice.provider_table:
        config.setdefault("providers", {})[provider] = choice.provider_table
    if choice.model_table:
        models = config.setdefault("models", {})
        models[choice.name] = models.get(choice.name, {}) | choice.model_table


def write_config(config: dict[str, Any], path: Path) -> Path | None:
    """Write config.toml; the old file, if any, is kept beside it. Returns the copy's path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    backup = None
    if path.is_file():
        backup = path.with_name(path.name + ".bak")
        shutil.copy2(path, backup)
    path.write_text(dump_toml(config))
    return backup


# --- The whole setup -------------------------------------------------------------------------


def config_path() -> Path:
    return Path(os.environ.get("SHERU_CONFIG", USER_FILE)).expanduser()


def run_setup(
    prompts: Prompts | None = None,
    check: Callable[[str], bool] | None = None,
    in_chat: bool = False,
    **choosing: Any,
) -> dict[str, Any] | None:
    """Ask, write config.toml and auth.json, and return the new config. None if nothing
    changed.

    `check(model)` runs a short test of a model once it is saved; `choosing` passes test
    doubles to choose_model."""
    prompts = prompts or Prompts()
    try:
        return _setup(prompts, check, in_chat, choosing)
    except (EOFError, KeyboardInterrupt):
        prompts.say("\nSetup stopped. Anything saved before this point is kept.")
        return None


ADVISOR_NOTE = (
    "An advisor is a stronger model the working model can ask for advice, a few times "
    "per message. Each call costs that model's price per token, and sends it the "
    "conversation, including the files read."
)


def _setup(
    prompts: Prompts,
    check: Callable[[str], bool] | None,
    in_chat: bool,
    choosing: dict[str, Any],
) -> dict[str, Any] | None:
    path = config_path()
    config = load_file(path)
    prompts.say("Sheru setup. Settings go to config.toml and keys to auth.json, apart.")
    change_worker, change_advisor, remove_advisor = True, False, False
    first_time = not config.get("model")
    if not first_time:
        table = config.get("advisor")
        current = table.get("model") if isinstance(table, dict) else None
        options = [
            f"The working model (now {config['model']})",
            f"The advisor (now {current})" if current else "Add an advisor",
        ]
        if current:
            options.append("Remove the advisor")
        options.append("Nothing")
        index = pick(prompts, "What do you want to change?", options, default=len(options))
        if index == len(options) - 1:
            return None
        change_worker, change_advisor = index == 0, index == 1
        remove_advisor = index == 2
    try:
        worker = None
        if change_worker:
            worker = choose_model(prompts, "Where is the model that does the work?", **choosing)
        advisor = None
        if first_time:
            prompts.say("\n" + ADVISOR_NOTE)
            change_advisor = prompts.ask("Add an advisor? [y/N] ").strip().lower() in ("y", "yes")
        elif change_advisor:
            prompts.say(ADVISOR_NOTE)
        if change_advisor:
            advisor = choose_model(prompts, "Where is the advisor model?", **choosing)
    except SignInError as error:
        prompts.say(f"Sign-in did not finish: {error}. Nothing was changed.")
        return None
    for choice in (worker, advisor):
        if choice is not None and choice.key is not None:
            auth.set_key(*choice.key)
    new = merged(config, worker, advisor, remove_advisor)
    backup = write_config(new, path)
    prompts.say(f"\nSaved {path}" + (f" (the old one is {backup})" if backup else ""))
    if any(c is not None and c.key for c in (worker, advisor)):
        prompts.say(f"Saved the key in {auth.auth_path()}, readable only by you.")
    if remove_advisor:
        prompts.say("The advisor is removed.")
    if check is not None:
        for choice in (worker, advisor):
            if choice is None:
                continue
            # The advisor may have been renamed when it was saved.
            name = new["model"] if choice is worker else new["advisor"]["model"]
            question = f"Check {name} now with a few short requests?"
            # Enter means yes only when it is free: a paid check needs a typed yes.
            yes = ("y", "yes") if choice.paid else ("", "y", "yes")
            question += " It costs a little. [y/N] " if choice.paid else " [Y/n] "
            if prompts.ask(question).strip().lower() in yes:
                if not check(name):
                    prompts.say(f"The check failed. Then run: sheru doctor -m {name}")
    if not in_chat:
        prompts.say(
            "Done. Type /setup in a chat to change this. /login adds more providers, and "
            "/model lists every model they offer."
        )
    return new
