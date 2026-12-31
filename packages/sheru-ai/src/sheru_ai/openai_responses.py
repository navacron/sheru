"""OpenAI's Responses API ([proposal 07](../../../../docs/proposals/07-openai-responses.md)).

OpenAI's current models call tools only through this API, not Chat Completions. The request is
sent with `store: false`, so OpenAI keeps nothing between requests and each one carries the whole
conversation, as with every other provider. The model's reasoning comes back as an encrypted item.
It is kept in a ThinkingBlock and sent back with the tool calls it led to, so the model can go on
from its own reasoning (proposal 06 measured what losing it costs).
"""

import json
from collections.abc import AsyncGenerator
from typing import Any

import openai

from .errors import ProviderError, TransientError
from .openai_compat import _translate
from .types import (
    AssistantMessage,
    ContentBlock,
    ImageBlock,
    Message,
    MessageDone,
    ModelProfile,
    ModelRequest,
    StopReason,
    StreamEvent,
    TextBlock,
    TextDelta,
    ThinkingBlock,
    ThinkingDelta,
    ToolCall,
    ToolResultMessage,
    Usage,
    UserMessage,
    caption,
)

API = "responses"  # ThinkingBlock.api for reasoning items this provider wrote

_TEXT_DELTAS = {"response.output_text.delta"}
_THINKING_DELTAS = {"response.reasoning_summary_text.delta", "response.reasoning_text.delta"}


class OpenAIResponsesProvider:
    def __init__(
        self, base_url: str = "https://api.openai.com/v1", api_key: str | None = None
    ) -> None:
        # Always pass a key, so the SDK never sends OPENAI_API_KEY to a server it was not meant for.
        self._client = openai.AsyncOpenAI(
            base_url=base_url, api_key=api_key or "not-needed", max_retries=4
        )

    async def list_models(self) -> list[str]:
        try:
            return [model.id for model in (await self._client.models.list()).data]
        except openai.OpenAIError as error:
            raise _translate(error) from error

    async def stream(self, request: ModelRequest) -> AsyncGenerator[StreamEvent, None]:
        final: Any = None
        try:
            async with await self._client.responses.create(**to_params(request)) as events:
                async for event in events:
                    if event.type in _TEXT_DELTAS and event.delta:
                        yield TextDelta(text=event.delta)
                    elif event.type in _THINKING_DELTAS and event.delta:
                        yield ThinkingDelta(text=event.delta)
                    elif event.type in ("response.completed", "response.incomplete"):
                        final = event.response
                    elif event.type == "response.failed":
                        raise _failed(event.response)
                    elif event.type == "error":
                        raise TransientError(f"OpenAI error in stream: {event.message}")
        except openai.OpenAIError as error:
            raise _translate(error) from error
        if final is None:
            raise TransientError("The server closed the stream before the reply was complete")
        yield MessageDone(message=to_message(final, request))


def to_params(request: ModelRequest) -> dict[str, Any]:
    """Build the request. Equal requests must produce equal output, or caching breaks."""
    params: dict[str, Any] = {
        "model": request.model.id,
        "instructions": request.system,
        "input": _to_input(request.messages, request.model),
        "stream": True,
        "store": False,
        "max_output_tokens": request.max_output_tokens or request.model.max_output_tokens,
    }
    if request.tools:
        params["tools"] = [
            {
                "type": "function",
                "name": t.name,
                "description": t.description,
                "parameters": t.parameters,
            }
            for t in request.tools
        ]
    body = dict(request.model.extra_body)
    reasoning = body.get("reasoning")
    if isinstance(reasoning, dict):  # set by /thinking: also ask for a summary to show
        body["reasoning"] = {"summary": "auto"} | reasoning
        params["include"] = ["reasoning.encrypted_content"]
    if body:
        params["extra_body"] = body
    return params


def _to_input(messages: list[Message], model: ModelProfile) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    pending: list[dict[str, Any]] = []  # a turn's images, sent after its last result
    for message in messages:
        if pending and not isinstance(message, ToolResultMessage):
            items.append({"role": "user", "content": pending})
            pending = []
        if isinstance(message, UserMessage):
            content = [_text(message.text)]
            if model.image_input:
                content = [*map(_image, message.images), *content]
            items.append({"role": "user", "content": content})
        elif isinstance(message, ToolResultMessage):
            text = f"Error: {message.text}" if message.is_error else message.text
            items.append(
                {"type": "function_call_output", "call_id": message.call_id, "output": text}
            )
            if model.image_input and message.images:
                pending += [_text(caption(message)), *map(_image, message.images)]
        else:
            items.extend(_assistant_items(message, model.id))
    if pending:
        items.append({"role": "user", "content": pending})
    return items


def _assistant_items(message: AssistantMessage, model_id: str) -> list[dict[str, Any]]:
    """A reply as Responses items, in the order the model produced them."""
    items: list[dict[str, Any]] = []
    for block in message.content:
        if isinstance(block, ThinkingBlock):
            # Only the model that wrote it can read it, and only through this API.
            if block.api == API and block.signature and block.model == model_id:
                items.append(json.loads(block.signature))
        elif isinstance(block, TextBlock):
            items.append({"role": "assistant", "content": block.text})
        elif isinstance(block, ToolCall):
            # No item id: OpenAI checks ids against the reasoning they came with, and a call
            # from another model or provider has none that would match.
            items.append(
                {
                    "type": "function_call",
                    "call_id": block.id,
                    "name": block.name,
                    "arguments": json.dumps(block.arguments),
                }
            )
    return items


def _text(text: str) -> dict[str, Any]:
    return {"type": "input_text", "text": text}


def _image(image: ImageBlock) -> dict[str, Any]:
    return {"type": "input_image", "image_url": f"data:{image.mime_type};base64,{image.data}"}


def to_message(response: Any, request: ModelRequest) -> AssistantMessage:
    """The finished response as Sheru's message. Built from its output, not from the deltas."""
    content: list[ContentBlock] = []
    refused = False
    for item in response.output or []:
        if item.type == "reasoning":
            summary = "\n".join(part.text for part in item.summary or [])
            stored = item.model_dump(exclude_none=True, exclude={"status"})
            content.append(
                ThinkingBlock(
                    text=summary, signature=json.dumps(stored), model=request.model.id, api=API
                )
            )
        elif item.type == "message":
            for part in item.content:
                if part.type == "refusal":  # its explanation is in `refusal`, not `text`
                    refused = True
                    content.append(TextBlock(text=part.refusal))
                elif text := getattr(part, "text", None):
                    content.append(TextBlock(text=text))
        elif item.type == "function_call":
            content.append(_call(item.call_id, item.name, item.arguments))
    return AssistantMessage(
        content=content,
        stop_reason="refusal" if refused else _stop_reason(response, content),
        usage=_usage(response.usage, request.model),
        model=response.model or request.model.id,
    )


def _call(call_id: str, name: str, arguments: str) -> ToolCall:
    call = ToolCall(id=call_id, name=name, arguments={})
    try:
        parsed = json.loads(arguments or "{}")
    except json.JSONDecodeError as error:
        call.parse_error = f"Arguments are not valid JSON: {error}"
        return call
    if isinstance(parsed, dict):
        call.arguments = parsed
    else:
        call.parse_error = "Arguments must be a JSON object"
    return call


def _stop_reason(response: Any, content: list[ContentBlock]) -> StopReason:
    if response.status == "incomplete":
        reason = getattr(response.incomplete_details, "reason", None)
        return "refusal" if reason == "content_filter" else "length"
    return "tool_calls" if any(isinstance(b, ToolCall) for b in content) else "stop"


def _usage(usage: Any, model: ModelProfile) -> Usage:
    if usage is None:
        return Usage()
    details = usage.input_tokens_details
    cached = (details and details.cached_tokens) or 0
    result = Usage(
        input_tokens=max(0, (usage.input_tokens or 0) - cached),  # input includes cached
        cache_read_tokens=cached,
        output_tokens=usage.output_tokens or 0,
    )
    result.cost_usd = model.cost(result)
    return result


def _failed(response: Any) -> ProviderError:
    error = getattr(response, "error", None)
    message = getattr(error, "message", None) or "the response failed"
    code = getattr(error, "code", None)
    if code in ("server_error", "rate_limit_exceeded"):
        return TransientError(f"OpenAI error: {message}")
    return ProviderError(f"OpenAI error: {message}")
