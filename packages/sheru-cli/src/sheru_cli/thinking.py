"""How much the model thinks: /thinking, or `thinking = "off"` in a model's config section.

Each provider takes the setting in its own form, so it goes in the model's `extra_body`, which
is sent to the server as it is. Nothing in the agent changes. Local chat templates, such as
Qwen's, only turn thinking on or off; hosted models take a level, and Claude cannot turn it off.
Changing it alters the request, so the next request misses the prompt cache once.

A local server may also take a budget: at most so many tokens of thinking in one reply. A reply
holds both the thinking and the tool call, so the budget must stay below the output limit. With
none, a long think can fill the whole reply and leave no room for the call.
"""

from typing import Any

from sheru_ai import ModelProfile

LEVELS = ("off", "on", "low", "medium", "high")  # on: local servers only
BUDGET_FIELD = "thinking_token_budget"  # what vLLM-style servers, and Pi, call it


def style(settings: dict[str, Any]) -> str:
    """Which form a provider understands: anthropic, responses, openrouter, openai or local."""
    if settings.get("kind") == "anthropic":
        return "anthropic"
    if settings.get("kind") == "openai-responses":
        return "responses"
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
            case "openrouter" | "responses":
                body.setdefault("reasoning", {})["effort"] = level
            case _:
                body["reasoning_effort"] = level
    return model.model_copy(update={"extra_body": body})


def budget_problem(kind: str, model: ModelProfile, tokens: int) -> str | None:
    """Why `tokens` cannot be the budget, or None if it can."""
    if kind != "local":
        return "A thinking budget is for local servers. Hosted models take a level."
    if tokens < 1:
        return "The budget is a number of tokens, at least 1."
    if tokens >= model.max_output_tokens:
        return (
            f"The budget must be below the output limit, {model.max_output_tokens} tokens, "
            "to leave room in the reply for the tool call."
        )
    return None


def with_budget(model: ModelProfile, tokens: int | None) -> ModelProfile:
    """The model with a thinking budget, or with none if None."""
    body = dict(model.extra_body)
    body.pop(BUDGET_FIELD, None)
    if tokens is not None:
        body[BUDGET_FIELD] = tokens
    return model.model_copy(update={"extra_body": body})


def current(model: ModelProfile) -> str:
    """The setting, as /thinking shows it."""
    budget = model.extra_body.get(BUDGET_FIELD)
    text = _level(model)
    return f"{text}, at most {budget} tokens a reply" if budget else text


def _level(model: ModelProfile) -> str:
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
