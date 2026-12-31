"""The Responses API adapter, over real HTTP."""

import json

import pytest
from sheru_ai import (
    AuthError,
    ContextOverflowError,
    ImageBlock,
    MessageDone,
    ModelProfile,
    ModelRequest,
    OpenAIResponsesProvider,
    TextBlock,
    TextDelta,
    ThinkingDelta,
    ToolCall,
    ToolResultMessage,
    ToolSpec,
    TransientError,
    UserMessage,
)
from sheru_ai.anthropic_provider import to_params as anthropic_params
from sheru_ai.openai_compat import to_params as chat_params

MODEL = ModelProfile(id="gpt", context_window=1000, max_output_tokens=100)
REASONING = {
    "type": "reasoning",
    "id": "rs_1",
    "summary": [{"type": "summary_text", "text": "check the file first"}],
    "encrypted_content": "SEALED",
}
CALL = {
    "type": "function_call",
    "id": "fc_1",
    "call_id": "call_1",
    "name": "read",
    "arguments": '{"path": "a.py"}',
    "status": "completed",
}


def request(*messages, model=MODEL, **kwargs) -> ModelRequest:
    return ModelRequest(
        model=model, system="sys", messages=list(messages or [UserMessage(text="hi")]), **kwargs
    )


def done(*output, status="completed", usage=None, details=None) -> dict:
    response = {
        "id": "resp_1",
        "object": "response",
        "model": "gpt-served",
        "status": status,
        "output": list(output),
        "incomplete_details": details,
        "usage": usage
        or {
            "input_tokens": 100,
            "input_tokens_details": {"cached_tokens": 60},
            "output_tokens": 7,
            "output_tokens_details": {"reasoning_tokens": 5},
            "total_tokens": 107,
        },
    }
    kind = "response.completed" if status == "completed" else "response.incomplete"
    return {"type": kind, "response": response}


def text_item(text: str) -> dict:
    return {
        "type": "message",
        "id": "msg_1",
        "role": "assistant",
        "status": "completed",
        "content": [{"type": "output_text", "text": text, "annotations": []}],
    }


async def collect(server, req=None):
    provider = OpenAIResponsesProvider(server.url, "key")
    events = [e async for e in provider.stream(req or request())]
    assert isinstance(events[-1], MessageDone)
    return events[:-1], events[-1].message


async def test_text_thinking_and_usage(server):
    server.openai_responses(
        {"type": "response.reasoning_summary_text.delta", "delta": "check"},
        {"type": "response.output_text.delta", "delta": "Hel"},
        {"type": "response.output_text.delta", "delta": "lo"},
        done(REASONING, text_item("Hello")),
    )
    events, message = await collect(server)
    assert events == [ThinkingDelta(text="check"), TextDelta(text="Hel"), TextDelta(text="lo")]
    thinking, text = message.content
    assert text == TextBlock(text="Hello")
    assert thinking.text == "check the file first" and thinking.api == "responses"
    assert json.loads(thinking.signature)["encrypted_content"] == "SEALED"
    assert message.stop_reason == "stop" and message.model == "gpt-served"
    assert (message.usage.input_tokens, message.usage.cache_read_tokens) == (40, 60)
    assert message.usage.output_tokens == 7


async def test_a_tool_call_and_its_reasoning_go_back_in_order(server):
    server.openai_responses(done(REASONING, CALL))
    _, first = await collect(server)
    assert first.stop_reason == "tool_calls"
    assert first.tool_calls == [ToolCall(id="call_1", name="read", arguments={"path": "a.py"})]
    server.openai_responses(done(text_item("ok")))
    result = ToolResultMessage(call_id="call_1", tool_name="read", text="print(1)")
    tools = [ToolSpec(name="read", description="d", parameters={"type": "object"})]
    await collect(server, request(UserMessage(text="go"), first, result, tools=tools))
    sent = server.requests[1]
    assert sent["instructions"] == "sys" and sent["store"] is False
    assert sent["max_output_tokens"] == 100
    assert sent["tools"] == [
        {"type": "function", "name": "read", "description": "d", "parameters": {"type": "object"}}
    ]
    user, reasoning, call, output = sent["input"]
    assert user == {"role": "user", "content": [{"type": "input_text", "text": "go"}]}
    assert reasoning["id"] == "rs_1" and reasoning["encrypted_content"] == "SEALED"
    assert call == {
        "type": "function_call",
        "call_id": "call_1",
        "name": "read",
        "arguments": '{"path": "a.py"}',
    }
    assert output == {"type": "function_call_output", "call_id": "call_1", "output": "print(1)"}


async def test_reasoning_goes_only_to_the_model_that_wrote_it(server):
    server.openai_responses(done(REASONING, CALL))
    _, first = await collect(server)
    result = ToolResultMessage(call_id="call_1", tool_name="read", text="x")
    history = [UserMessage(text="go"), first, result]
    server.openai_responses(done(text_item("ok")))
    await collect(server, request(*history, model=MODEL.model_copy(update={"id": "other"})))
    assert "SEALED" not in str(server.requests[1])
    # Nor to Claude or a Chat Completions server, which cannot read it.
    assert "SEALED" not in str(anthropic_params(request(*history)))
    assert "SEALED" not in str(chat_params(request(*history)))


async def test_a_cut_off_reply_is_length_and_a_filtered_one_a_refusal(server):
    server.openai_responses(
        done(text_item("par"), status="incomplete", details={"reason": "max_output_tokens"})
    )
    _, message = await collect(server)
    assert message.stop_reason == "length"
    server.openai_responses(done(status="incomplete", details={"reason": "content_filter"}))
    _, message = await collect(server)
    assert message.stop_reason == "refusal"


async def test_a_refusal_keeps_its_explanation(server):
    refusal = text_item("") | {
        "content": [{"type": "refusal", "refusal": "I can't help with that."}]
    }
    server.openai_responses(done(refusal))
    _, message = await collect(server)
    assert message.stop_reason == "refusal" and message.text == "I can't help with that."


async def test_bad_arguments_are_reported_not_guessed(server):
    server.openai_responses(done(CALL | {"arguments": '{"path": '}))
    _, message = await collect(server)
    assert message.tool_calls[0].parse_error and message.tool_calls[0].arguments == {}


async def test_thinking_level_asks_for_a_summary_and_the_sealed_reasoning(server):
    model = MODEL.model_copy(update={"extra_body": {"reasoning": {"effort": "high"}}})
    server.openai_responses(done(text_item("ok")))
    await collect(server, request(model=model))
    sent = server.requests[0]
    assert sent["reasoning"] == {"summary": "auto", "effort": "high"}
    assert sent["include"] == ["reasoning.encrypted_content"]
    server.openai_responses(done(text_item("ok")))
    await collect(server)
    assert "reasoning" not in server.requests[1] and "include" not in server.requests[1]


async def test_images_follow_their_result(server):
    model = MODEL.model_copy(update={"image_input": True})
    image = ImageBlock(mime_type="image/png", data="QUJD")
    server.openai_responses(done(REASONING, CALL))
    _, first = await collect(server, request(model=model))
    result = ToolResultMessage(call_id="call_1", tool_name="read", text="an image", images=[image])
    server.openai_responses(done(text_item("ok")))
    await collect(server, request(UserMessage(text="go"), first, result, model=model))
    last = server.requests[1]["input"][-1]
    assert last["role"] == "user"
    assert last["content"][-1] == {"type": "input_image", "image_url": "data:image/png;base64,QUJD"}


async def test_a_stream_that_ends_early_can_be_retried(server):
    server.openai_responses({"type": "response.output_text.delta", "delta": "Hel"})
    with pytest.raises(TransientError):
        await collect(server)


async def test_a_failed_response_is_an_error(server):
    failed = done() | {"type": "response.failed"}
    failed["response"]["error"] = {"code": "invalid_prompt", "message": "nope"}
    server.openai_responses(failed)
    with pytest.raises(Exception, match="nope"):
        await collect(server)


@pytest.mark.parametrize(
    ("status", "body", "error"),
    [
        (401, {"error": {"message": "bad key sk-123"}}, AuthError),
        (
            400,
            {"error": {"message": "too long", "code": "context_length_exceeded"}},
            ContextOverflowError,
        ),
    ],
)
async def test_errors_are_translated(server, status, body, error):
    server.error(status, body)
    with pytest.raises(error) as raised:
        await collect(server)
    assert "sk-123" not in str(raised.value)
