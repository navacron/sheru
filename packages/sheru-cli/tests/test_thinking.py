"""/thinking: one setting, in each provider's own form."""

import pytest
from sheru_ai import ModelProfile
from sheru_cli import thinking
from sheru_cli.config import ConfigError, profile

MODEL = ModelProfile(
    id="m", context_window=32_768, max_output_tokens=4_096, extra_body={"top_k": 20}
)


def test_each_provider_gets_its_own_form():
    assert thinking.apply(MODEL, "local", "off").extra_body == {
        "top_k": 20,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    assert thinking.apply(MODEL, "anthropic", "low").extra_body["output_config"] == {
        "effort": "low"
    }
    assert thinking.apply(MODEL, "openrouter", "high").extra_body["reasoning"] == {"effort": "high"}
    assert thinking.apply(MODEL, "openai", "medium").extra_body["reasoning_effort"] == "medium"


def test_default_takes_the_setting_out_and_keeps_the_rest():
    off = thinking.apply(MODEL, "local", "off")
    assert thinking.current(off) == "off"
    assert thinking.apply(off, "local", "on").extra_body["chat_template_kwargs"] == {
        "enable_thinking": True
    }
    back = thinking.apply(off, "local", None)
    assert back.extra_body == {"top_k": 20}
    assert thinking.current(back).startswith("default")
    assert MODEL.extra_body == {"top_k": 20}  # the original is not changed


def test_other_template_settings_survive():
    model = MODEL.model_copy(update={"extra_body": {"chat_template_kwargs": {"x": 1}}})
    off = thinking.apply(model, "local", "off")
    assert thinking.apply(off, "local", None).extra_body == {"chat_template_kwargs": {"x": 1}}


def test_levels_a_provider_cannot_take_are_refused():
    assert thinking.problem("local", "off") is None
    assert thinking.problem("anthropic", "off") is not None
    assert thinking.problem("openai", "on") is not None
    assert thinking.problem("local", "lots") is not None


def test_the_provider_is_known_from_its_settings():
    assert thinking.style({"kind": "anthropic"}) == "anthropic"
    assert (
        thinking.style({"base_url": "https://openrouter.ai/api/v1", "paid": True}) == "openrouter"
    )
    assert thinking.style({"base_url": "https://api.openai.com/v1"}) == "openai"
    assert thinking.style({"kind": "openai-responses"}) == "responses"
    assert thinking.style({"base_url": "http://localhost:8000/v1"}) == "local"


def test_a_model_section_can_turn_thinking_off():
    config = {"models": {"local/qwen": {"thinking": "off"}}}
    model = profile(config, "local", "qwen", paid=False)
    assert model.extra_body["chat_template_kwargs"] == {"enable_thinking": False}


def test_a_model_section_can_cap_thinking():
    config = {"models": {"local/qwen": {"thinking_budget": 3000}}}
    model = profile(config, "local", "qwen", paid=False)
    assert model.extra_body == {"thinking_token_budget": 3000}
    assert thinking.current(model) == "default (the server decides), at most 3000 tokens a reply"


@pytest.mark.parametrize("budget", [4096, 0, "lots"])
def test_a_budget_must_leave_room_for_the_tool_call(budget):
    config = {"models": {"local/qwen": {"thinking_budget": budget}}}  # output limit 4096
    with pytest.raises(ConfigError, match="thinking_budget"):
        profile(config, "local", "qwen", paid=False)


def test_hosted_models_take_no_budget():
    model = profile({}, "local", "qwen", paid=False)
    assert "local servers" in thinking.budget_problem("anthropic", model, 1000)


def test_the_responses_api_takes_a_level_as_reasoning_effort():
    model = thinking.apply(profile({}, "local", "qwen", paid=False), "responses", "high")
    assert model.extra_body == {"reasoning": {"effort": "high"}}
    assert thinking.current(model) == "high"
