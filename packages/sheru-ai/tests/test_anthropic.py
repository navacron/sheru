import pytest
from sheru_ai import (
    AnthropicProvider,
    AuthError,
    ContextOverflowError,
    MessageDone,
    ModelProfile,
    ModelRequest,
    ProviderError,
    TextDelta,
    ThinkingBlock,
    ThinkingDelta,
    ToolCall,
    ToolResultMessage,
    ToolSpec,
    TransientError,
    UserMessage,
    reply,
)

MODEL = ModelProfile(
    id="m",
    context_window=1000,
    max_output_tokens=100,
    input_price=4,
    cache_read_price=0.2,
    cache_write_price=5,
    output_price=20,
)


def request(*messages, **kwargs) -> ModelRequest:
    messages = messages or (UserMessage(text="hi"),)
    return ModelRequest(model=MODEL, system="sys", messages=list(messages), **kwargs)


def block(index: int, start: dict, *deltas: dict) -> list[dict]:
    return [
        {"type": "content_block_start", "index": index, "content_block": start},
        *({"type": "content_block_delta", "index": index, "delta": d} for d in deltas),
        {"type": "content_block_stop", "index": index},
    ]


def message(*blocks: list[dict], stop: str = "end_turn") -> list[dict]:
    usage = {
        "input_tokens": 10,
        "output_tokens": 1,
        "cache_read_input_tokens": 200,
        "cache_creation_input_tokens": 30,
    }
    start = {
        "id": "msg", "type": "message", "role": "assistant", "content": [], "model": "served",
        "stop_reason": None, "stop_sequence": None, "usage": usage,
    }  # fmt: skip
    return [
        {"type": "message_start", "message": start},
        *(event for b in blocks for event in b),
        {
            "type": "message_delta",
            "delta": {"stop_reason": stop, "stop_sequence": None},
            "usage": {"output_tokens": 50},
        },
        {"type": "message_stop"},
    ]


TEXT = block(0, {"type": "text", "text": ""}, {"type": "text_delta", "text": "ok"})


async def collect(server, req=None):
    provider = AnthropicProvider(base_url=server.url, api_key="k")
    events = [e async for e in provider.stream(req or request())]
    assert isinstance(events[-1], MessageDone)
    return events[:-1], events[-1].message


async def test_full_reply_round_trips(server):
    tool = {"type": "tool_use", "id": "t1", "name": "read", "input": {}}
    blocks = [
        block(
            0,
            {"type": "thinking", "thinking": "", "signature": ""},
            {"type": "thinking_delta", "thinking": "hmm"},
            {"type": "signature_delta", "signature": "SIG"},
        ),
        block(1, {"type": "redacted_thinking", "data": "HIDDEN"}),
        block(2, {"type": "text", "text": ""}, {"type": "text_delta", "text": "Reading"}),
        block(
            3,
            tool,
            {"type": "input_json_delta", "partial_json": '{"path":'},
            {"type": "input_json_delta", "partial_json": ' "x"}'},
        ),
    ]
    server.anthropic(*message(*blocks, stop="tool_use"))
    events, got = await collect(server)
    assert events == [ThinkingDelta(text="hmm"), TextDelta(text="Reading")]
    assert got.stop_reason == "tool_calls"
    assert got.tool_calls == [ToolCall(id="t1", name="read", arguments={"path": "x"})]
    usage = got.usage
    assert (usage.input_tokens, usage.cache_read_tokens, usage.cache_write_tokens) == (10, 200, 30)
    assert usage.output_tokens == 50
    assert usage.cost_usd == pytest.approx((10 * 4 + 200 * 0.2 + 30 * 5 + 50 * 20) / 1e6)

    server.anthropic(*message(TEXT))
    result = ToolResultMessage(call_id="t1", tool_name="read", text="data")
    await collect(server, request(UserMessage(text="hi"), got, result))
    assert server.requests[1]["messages"][1]["content"] == [
        {"type": "thinking", "thinking": "hmm", "signature": "SIG"},
        {"type": "redacted_thinking", "data": "HIDDEN"},
        {"type": "text", "text": "Reading"},
        {"type": "tool_use", "id": "t1", "name": "read", "input": {"path": "x"}},
    ]


async def test_request_format(server):
    server.anthropic(*message(TEXT))
    history = [
        UserMessage(text="go"),
        reply(
            ThinkingBlock(text="from another vendor"),
            ToolCall(id="functions.t:0", name="t", arguments={}),
            ToolCall(id="b", name="t", arguments={}),
        ),
        ToolResultMessage(call_id="functions.t:0", tool_name="t", text="1"),
        ToolResultMessage(call_id="b", tool_name="t", text="2", is_error=True),
        UserMessage(text="also"),
    ]
    tools = [ToolSpec(name="t", description="d", parameters={"type": "object"})]
    await collect(server, request(*history, tools=tools))
    sent = server.requests[0]
    assert [m["role"] for m in sent["messages"]] == ["user", "assistant", "user"]
    calls, results = sent["messages"][1]["content"], sent["messages"][2]["content"]
    assert [c["type"] for c in calls] == ["tool_use", "tool_use"]
    assert calls[0]["id"] == results[0]["tool_use_id"] == "functions_t_0"
    assert results[1]["is_error"] is True
    # One cache point after the system prompt, one after the newest message, none elsewhere.
    assert sent["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert results[-1]["cache_control"] == {"type": "ephemeral"}
    assert str(sent).count("cache_control") == 2


@pytest.mark.parametrize(
    ("stop", "expected"),
    [("max_tokens", "length"), ("model_context_window_exceeded", "length"), ("refusal", "refusal")],
)
async def test_stop_reasons(server, stop, expected):
    server.anthropic(*message(TEXT, stop=stop))
    _, got = await collect(server)
    assert got.stop_reason == expected


async def test_unknown_stop_reason_is_an_error(server):
    server.anthropic(*message(TEXT, stop="schema_enforcement_failed"))
    with pytest.raises(ProviderError, match="schema_enforcement_failed"):
        await collect(server)


def api_error(kind: str, text: str) -> dict:
    return {"type": "error", "error": {"type": kind, "message": text}}


@pytest.mark.parametrize(
    ("status", "body", "expected"),
    [
        (401, api_error("authentication_error", "invalid x-api-key"), AuthError),
        (
            400,
            api_error("invalid_request_error", "prompt is too long: 9 > 5"),
            ContextOverflowError,
        ),
        (400, api_error("invalid_request_error", "bad field"), ProviderError),
    ],
)
async def test_errors(server, status, body, expected):
    server.error(status, body)
    with pytest.raises(ProviderError) as caught:
        await collect(server)
    assert type(caught.value) is expected


async def test_error_in_the_middle_of_a_stream(server):
    server.anthropic(*message(TEXT)[:3], api_error("overloaded_error", "Overloaded"))
    with pytest.raises(TransientError):
        await collect(server)


async def test_retries_before_the_reply_starts(server):
    server.error(529, api_error("overloaded_error", "Overloaded"))
    server.anthropic(*message(TEXT))
    _, got = await collect(server)
    assert got.text == "ok"


async def test_missing_credentials(server, monkeypatch, tmp_path):
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    provider = AnthropicProvider(base_url=server.url)
    with pytest.raises(AuthError):
        async for _ in provider.stream(request()):
            pass


async def test_models_are_listed_with_their_input_limit(server):
    model = {"type": "model", "display_name": "C", "created_at": "2026-01-01T00:00:00Z"}
    server.json(
        {
            "data": [
                model | {"id": "claude-a", "max_input_tokens": 1_000_000},
                model | {"id": "claude-b"},
            ],
            "has_more": False,
            "first_id": "claude-a",
            "last_id": "claude-b",
        }
    )
    provider = AnthropicProvider(base_url=server.url, api_key="k")
    assert await provider.list_models() == {"claude-a": 1_000_000, "claude-b": None}
    assert server.requests[0]["path"].startswith("/v1/models")
