import pytest
from sheru_ai import (
    AuthError,
    ContextOverflowError,
    MessageDone,
    ModelProfile,
    ModelRequest,
    OpenAICompatProvider,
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

MODEL = ModelProfile(id="m", context_window=1000, max_output_tokens=100)


def request(*messages, **kwargs) -> ModelRequest:
    messages = messages or (UserMessage(text="hi"),)
    return ModelRequest(model=MODEL, system="sys", messages=list(messages), **kwargs)


def delta(finish=None, **fields) -> dict:
    return {"choices": [{"index": 0, "delta": fields, "finish_reason": finish}]}


def call(index, id=None, name=None, arguments=None) -> dict:
    return {"index": index, "id": id, "function": {"name": name, "arguments": arguments}}


async def collect(server, req=None):
    provider = OpenAICompatProvider(server.url)
    events = [e async for e in provider.stream(req or request())]
    assert isinstance(events[-1], MessageDone)
    return events[:-1], events[-1].message


async def test_text_thinking_and_usage(server):
    server.openai(
        delta(reasoning_content="hmm"),
        delta(content="Hel"),
        delta(content="lo"),
        delta("stop"),
        {
            "usage": {
                "prompt_tokens": 100,
                "completion_tokens": 7,
                "total_tokens": 107,
                "prompt_tokens_details": {"cached_tokens": 60},
            }
        },
    )
    events, message = await collect(server)
    assert events == [ThinkingDelta(text="hmm"), TextDelta(text="Hel"), TextDelta(text="lo")]
    assert message.text == "Hello"
    assert message.stop_reason == "stop"
    usage = message.usage
    assert (usage.input_tokens, usage.cache_read_tokens, usage.output_tokens) == (40, 60, 7)
    assert usage.total_input == 100
    assert usage.cost_usd is None


async def test_parallel_calls_arriving_in_pieces(server):
    server.openai(
        delta(tool_calls=[call(0, "a", "read", '{"pa')]),
        delta(tool_calls=[call(0, arguments='th": "x"}')]),
        delta(tool_calls=[call(1, "b", "read", '{"path": "y"}')]),
        delta("tool_calls"),
    )
    _, message = await collect(server)
    assert [(c.id, c.arguments) for c in message.tool_calls] == [
        ("a", {"path": "x"}),
        ("b", {"path": "y"}),
    ]
    assert message.stop_reason == "tool_calls"


async def test_server_quirks(server):
    """Every call has index 0, one has no id, and the finish reason is wrong."""
    server.openai(
        delta(tool_calls=[call(0, "a", "one", "{}")]),
        delta(tool_calls=[call(0, "b", "two", "")]),
        delta("stop"),
    )
    server.openai(delta(tool_calls=[call(0, None, "one", "{}")]), delta("stop"))
    _, message = await collect(server)
    assert [(c.id, c.name) for c in message.tool_calls] == [("a", "one"), ("b", "two")]
    assert message.stop_reason == "tool_calls"
    _, message = await collect(server)
    assert message.tool_calls[0].id.startswith("call_")


@pytest.mark.parametrize("arguments", ['{"path": ', "[1]"])
async def test_bad_arguments_are_reported_not_guessed(server, arguments):
    server.openai(delta(tool_calls=[call(0, "a", "read", arguments)]), delta("tool_calls"))
    _, message = await collect(server)
    assert message.tool_calls[0].parse_error
    assert message.tool_calls[0].arguments == {}


async def test_request_format(server):
    server.openai(delta("stop", content="ok"))
    history = [
        UserMessage(text="go"),
        reply(ThinkingBlock(text="secret"), "sure", ToolCall(id="1", name="t", arguments={"a": 1})),
        ToolResultMessage(call_id="1", tool_name="t", text="broke", is_error=True),
    ]
    await collect(
        server, request(*history, tools=[ToolSpec(name="t", description="d", parameters={})])
    )
    sent = server.requests[0]
    assert [m["role"] for m in sent["messages"]] == ["system", "user", "assistant", "tool"]
    assert sent["messages"][2]["tool_calls"][0]["function"] == {
        "name": "t",
        "arguments": '{"a": 1}',
    }
    assert sent["messages"][3]["content"] == "Error: broke"
    assert "secret" not in str(sent)  # no field: written by another provider
    assert sent["tools"][0]["function"]["name"] == "t"
    assert sent["max_tokens"] == 100


async def test_equal_requests_send_equal_bytes(server):
    for _ in range(2):
        server.openai(delta("stop", content="ok"))
        await collect(server)
    assert server.raw[0] == server.raw[1]


async def test_does_not_leak_openai_key_to_other_servers(server, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-real")
    server.openai(delta("stop", content="ok"))
    await collect(server)
    assert "sk-real" not in str(server.headers)


@pytest.mark.parametrize(
    ("status", "message", "expected"),
    [
        (401, "Incorrect API key provided: sk-abc", AuthError),
        (
            400,
            "the request exceeds the available context size, try increasing it",
            ContextOverflowError,
        ),
        (400, "This model's maximum context length is 1000 tokens", ContextOverflowError),
        (400, "prompt too long; exceeded max context length by 5 tokens", ContextOverflowError),
        (
            400,
            "tokens to keep from the initial prompt is greater than the context length",
            ContextOverflowError,
        ),
        (404, "model 'x' not found", ProviderError),
    ],
)
async def test_errors(server, status, message, expected):
    server.error(status, {"error": {"message": message}})
    with pytest.raises(ProviderError) as caught:
        await collect(server)
    assert type(caught.value) is expected
    assert "sk-abc" not in str(caught.value)


async def test_refusal_shows_the_server_reason(server):
    server.error(403, {"error": {"message": "Host h is not allowed"}})
    with pytest.raises(AuthError, match="Host h is not allowed"):
        await collect(server)


async def test_retries_before_the_reply_starts(server):
    server.error(429, {"error": {"message": "slow down"}})
    server.openai(delta("stop", content="ok"))
    _, message = await collect(server)
    assert message.text == "ok"


async def test_gives_up_after_retries(server):
    for _ in range(5):
        server.error(503, {"error": {"message": "loading model"}})
    with pytest.raises(TransientError):
        await collect(server)


async def test_cut_off_stream_is_an_error(server):
    server.openai(delta(content="half"), done=False)
    with pytest.raises(TransientError):
        await collect(server)


async def test_unreachable_server():
    provider = OpenAICompatProvider("http://127.0.0.1:1", max_retries=0)
    with pytest.raises(TransientError, match="running"):
        async for _ in provider.stream(request()):
            pass


def test_normalize_base_url_accepts_endpoint_urls():
    from sheru_ai import normalize_base_url

    assert normalize_base_url("http://h:8000/v1") == "http://h:8000/v1"
    assert normalize_base_url("http://h:8000/v1/") == "http://h:8000/v1"
    assert normalize_base_url("http://h:8000/v1/chat/completions") == "http://h:8000/v1"
    assert normalize_base_url("http://h:8000/v1/models") == "http://h:8000/v1"


async def test_thinking_goes_back_in_the_field_it_came_in(server):
    server.openai(delta(reasoning="plan: look first"), delta("stop", content="ok"))
    _, first = await collect(server)
    assert first.content[0] == ThinkingBlock(text="plan: look first", field="reasoning", model="m")
    server.openai(delta("stop", content="done"))
    await collect(server, request(UserMessage(text="go"), first, UserMessage(text="more")))
    assert server.requests[1]["messages"][2] == {
        "role": "assistant",
        "content": "ok",
        "reasoning": "plan: look first",
    }


async def test_another_models_thinking_is_left_out_after_a_switch(server):
    server.openai(delta(reasoning="plan: look first"), delta("stop", content="ok"))
    _, first = await collect(server)
    other = MODEL.model_copy(update={"id": "other"})
    server.openai(delta("stop", content="done"))
    history = [UserMessage(text="go"), first, UserMessage(text="more")]
    await collect(server, ModelRequest(model=other, system="s", messages=history))
    assert "plan: look first" not in str(server.requests[1])


async def test_a_thinking_budget_leaves_room_in_a_shorter_reply(server):
    model = MODEL.model_copy(update={"extra_body": {"thinking_token_budget": 60}})
    for limit, sent in ((None, 60), (40, 30)):  # the model's limit is 100
        server.openai(delta("stop", content="ok"))
        req = ModelRequest(
            model=model, system="s", messages=[UserMessage(text="hi")], max_output_tokens=limit
        )
        await collect(server, req)
        assert server.requests[-1]["thinking_token_budget"] == sent
