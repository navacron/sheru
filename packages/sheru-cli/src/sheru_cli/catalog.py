"""Every model you can reach, for `/model` and `/advisor` to list.

Each provider is asked what it offers: hosted ones that have a key (from `/login`,
`sheru auth login` or the environment), and local servers, which answer or don't.
Nothing is stored: the list is fetched when you open it.
"""

import asyncio
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any

from sheru_ai import LOCAL_SERVERS, AnthropicProvider

from . import first_run
from .config import ConfigError, _providers, find_key

SHOWN = 20  # at most this many in the list at once; type more of a name to narrow it
# OpenAI also lists models that cannot chat. Names with these words are left out.
NOT_CHAT = re.compile(
    r"embedding|tts|whisper|dall-e|image|moderation|transcribe|realtime|audio|search|"
    r"davinci|babbage|sora",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Offered:
    name: str  # provider/model, as /model takes it
    window: int | None = None  # the context length the provider reports, if it does
    images: bool = False  # the provider says the model accepts images

    def settings(self) -> dict[str, Any]:
        """What the provider told us, as a [models."name"] table would say it."""
        table: dict[str, Any] = {"context_window": self.window} if self.window else {}
        return table | ({"image_input": True} if self.images else {})


@dataclass
class Listing:
    models: list[Offered] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)  # "openai: could not list its models"
    # Where each server on this computer or your network is, so two local ones can be told apart.
    addresses: dict[str, str] = field(default_factory=dict)


def paid(settings: dict[str, Any]) -> bool:
    """As config.resolve decides it."""
    kind = settings.get("kind")
    return kind == "anthropic" or bool(settings.get("paid", kind == "openai-responses"))


Lister = Callable[[str, dict[str, Any], str | None], list[Offered] | None]


def list_provider(name: str, settings: dict[str, Any], key: str | None) -> list[Offered] | None:
    """One provider's models, or None if it did not answer."""
    if settings.get("kind") == "anthropic":
        return _anthropic(name, settings, key)
    url = settings.get("base_url")
    if not url:
        return None
    hosted = paid(settings)
    listed = first_run.probe(url, timeout=10.0 if hosted else 1.0, key=key)
    if listed is None:
        return None
    return [
        Offered(f"{name}/{model}", info.window, info.images)
        for model, info in listed.items()  # the provider's order: newest first, where it has one
        if settings.get("kind") != "openai-responses" or not NOT_CHAT.search(model)
        if not model.endswith(":batch")  # OpenRouter's copies for batch work, not for a chat
    ]


def _anthropic(name: str, settings: dict[str, Any], key: str | None) -> list[Offered] | None:
    # With no key, the provider uses an `ant auth login` sign-in if there is one.
    provider = AnthropicProvider(base_url=settings.get("base_url"), api_key=key, max_retries=0)
    try:
        listed = asyncio.run(asyncio.wait_for(provider.list_models(), 10))
    except Exception:  # no key and no sign-in, or no network: it is left out of the list
        return None
    return [Offered(f"{name}/{model}", window or None) for model, window in listed.items()]


def available(config: dict[str, Any], lister: Lister = list_provider) -> Listing:
    """Every reachable provider's models: your own servers first, then the hosted ones."""
    providers = _providers(config)
    order = [*config.get("providers", {}), "local", *LOCAL_SERVERS, *providers]
    asked: list[tuple[str, dict[str, Any], str | None, bool]] = []
    urls: set[str] = set()
    for name in dict.fromkeys(order):
        settings = providers[name]
        # localhost and 127.0.0.1 are the same server: ask it once
        url = (settings.get("base_url") or "").strip().rstrip("/").replace("127.0.0.1", "localhost")
        if url in urls:  # the same server under two names: ask it once
            continue
        try:
            key = find_key(name, settings)
        except ConfigError:  # a hosted provider with no key: not logged in
            continue
        if url:
            urls.add(url)
        asked.append((name, settings, key, paid(settings) and key is not None))
    listing = Listing()
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda a: lister(a[0], a[1], a[2]), asked))
    for (name, settings, _, expected), models in zip(asked, results, strict=True):
        if models:
            listing.models += models
            if not paid(settings) and settings.get("base_url"):
                listing.addresses[name] = settings["base_url"]
        elif expected:  # a key, but no list: worth saying, unlike a local server that is off
            listing.problems.append(f"{name}: could not list its models")
    return listing


def matching(models: list[Offered], text: str) -> list[Offered]:
    """Models whose name has every word of `text`, in any order. A slash separates words too,
    so "openrouter/claude" finds openrouter/anthropic/claude-opus-5.5."""
    words = [w for w in re.split(r"[\s/]+", text.lower()) if w]
    return [m for m in models if all(w in m.name.lower() for w in words)]


def choose(prompts: first_run.Prompts, listing: Listing, keep: str | None = None) -> Offered | None:
    """Choose a model: open one provider's list by number, or search all by words. A whole name,
    or a search that finds one model, chooses it. A long list comes in pages of SHOWN, with +
    and - to move. Enter keeps `keep`."""
    models = listing.models
    if not models:
        prompts.say("No models found. /login adds a provider; a local server must be running.")
        return None
    providers: dict[str, list[Offered]] = {}
    for model in models:
        providers.setdefault(model.name.split("/", 1)[0], []).append(model)
    names = list(providers)
    by_provider = len(models) > SHOWN and len(providers) > 1  # start from the providers
    shown, start, show = models, 0, True
    kept = f"Enter keeps {keep}" if keep else "Enter chooses none"
    while True:
        if show and by_provider:
            prompts.say(f"{len(models)} models from {len(names)} providers:")
            for number, name in enumerate(names, 1):
                where = listing.addresses.get(name)
                at = f" at {where}" if where else ""
                prompts.say(f"  {number}. {name}{at}: {plural(len(providers[name]))}")
        elif show:
            for number, model in enumerate(shown[start : start + SHOWN], start + 1):
                size = f"  ({model.window:,} tokens)" if model.window else ""
                prompts.say(f"  {number}. {model.name}{size}")
            if len(shown) > SHOWN:
                end = min(start + SHOWN, len(shown))
                prompts.say(
                    f"  Showing {start + 1}-{end} of {len(shown)}. + shows more, - goes back."
                )
        show = True
        what = "a provider" if by_provider else "a model"
        answer = prompts.ask(f"Number for {what}, or words to search ({kept}): ").strip()
        if not answer:
            return None
        if answer in ("+", "-") and not by_provider:
            step = SHOWN if answer == "+" else -SHOWN
            if 0 <= start + step < len(shown):
                start += step
            else:
                prompts.say("No more that way.")
                show = False
        elif answer.isdigit() and by_provider and 1 <= int(answer) <= len(names):
            shown, start, by_provider = providers[names[int(answer) - 1]], 0, False
        elif answer.isdigit() and not by_provider and 1 <= int(answer) <= len(shown):
            return shown[int(answer) - 1]
        elif exact := [m for m in models if m.name == answer]:
            return exact[0]  # a whole name chooses it
        elif found := matching(models, answer):
            if len(found) == 1:  # nothing left to choose between
                prompts.say(f"  {found[0].name}")
                return found[0]
            shown, start, by_provider = found, 0, False
        else:
            prompts.say(f"No model name has all of: {answer}. Try fewer words.")
            show = False  # stay where you were


def plural(count: int) -> str:
    return f"{count} model" + ("" if count == 1 else "s")
