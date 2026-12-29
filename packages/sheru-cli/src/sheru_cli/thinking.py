"""How much the model thinks: /thinking, or `thinking = "off"` in a model's config section.

Each provider takes the setting in its own form, so it goes in the model's `extra_body`, which
is sent to the server as it is. Nothing in the agent changes. Local chat templates, such as
Qwen's, only turn thinking on or off; hosted models take a level, and Claude cannot turn it off.
Changing it alters the request, so the next request misses the prompt cache once.
"""

from typing import Any

from sheru_ai import ModelProfile

LEVELS = ("off", "on", "low", "medium", "high")  # on: local servers only


def style(settings: dict[str, Any]) -> str:
    """Which form a provider understands: anthropic, openrouter, openai or local."""
    if settings.get("kind") == "anthropic":
        return "anthropic"
    url = str(settings.get("base_url", ""))
    if "openrouter.ai" in url:
        return "openrouter"
    if "api.openai.com" in url or settings.get("paid"):
        return "openai"
    return "local"


def problem(kind: str, level: str) -> str | None:
    """Why `level` cannot be used with this provider, or None if it can."""
    if level not in LEVELS:
        return f"Unknown level {level!r}: use off, on, low, medium, high or default."
    if level == "off" and kind != "local":
        return "This provider's models cannot turn thinking off; low is the least."
    if level == "on" and kind != "local":
        return "This provider takes a level: low, medium or high."
    return None


def _without(body: dict[str, Any]) -> dict[str, Any]:
    """`body` with any thinking setting taken out, and emptied tables dropped."""
    body = {key: dict(value) if isinstance(value, dict) else value for key, value in body.items()}
    body.pop("reasoning_effort", None)
    for table, key in (
        ("chat_template_kwargs", "enable_thinking"),
        ("output_config", "effort"),
        ("reasoning", "effort"),
    ):
        if isinstance(body.get(table), dict):
            body[table].pop(key, None)
            if not body[table]:
                del body[table]
    return body


def apply(model: ModelProfile, kind: str, level: str | None) -> ModelProfile:
    """The model with `level` set, or with no setting if None: the server decides."""
    body = _without(model.extra_body)
    if level is not None:
        match kind:
            case "local":
                table = body.setdefault("chat_template_kwargs", {})
                table["enable_thinking"] = level != "off"
            case "anthropic":
                body.setdefault("output_config", {})["effort"] = level
            case "openrouter":
                body.setdefault("reasoning", {})["effort"] = level
            case _:
                body["reasoning_effort"] = level
    return model.model_copy(update={"extra_body": body})


def current(model: ModelProfile) -> str:
    """The setting, as /thinking shows it."""
    body = model.extra_body
    template = body.get("chat_template_kwargs")
    if isinstance(template, dict) and "enable_thinking" in template:
        return "on" if template["enable_thinking"] else "off"
    for table in ("output_config", "reasoning"):
        if isinstance(body.get(table), dict) and "effort" in body[table]:
            return str(body[table]["effort"])
    if "reasoning_effort" in body:
        return str(body["reasoning_effort"])
    return "default (the server decides)"
