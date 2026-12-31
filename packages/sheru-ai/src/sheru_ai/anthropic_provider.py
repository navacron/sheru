"""Anthropic's Messages API."""

import re
from collections.abc import AsyncGenerator
from typing import Any

import anthropic

from .errors import (
    AuthError,
    ContextOverflowError,
    ProviderError,
    TransientError,
    looks_like_overflow,
)
from .types import (
    AssistantMessage,
    ContentBlock,
    ImageBlock,
    Message,
    MessageDone,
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

_CACHE = {"type": "ephemeral"}
_NO_CREDENTIALS = "No usable Anthropic credentials were found"
_STOP_REASONS: dict[str, StopReason] = {
    "end_turn": "stop",
    "stop_sequence": "stop",
    "tool_use": "tool_calls",
    "max_tokens": "length",
    "model_context_window_exceeded": "length",
    "refusal": "refusal",
}


class AnthropicProvider:
    def __init__(
        self, *, base_url: str | None = None, api_key: str | None = None, max_retries: int = 4
    ) -> None:
        # With no arguments the SDK finds credentials itself. It also retries failures that
        # happen before the reply starts, waiting as long as the server asks.
        self._client = anthropic.AsyncAnthropic(
            base_url=base_url, api_key=api_key, max_retries=max_retries
        )

    async def list_models(self) -> dict[str, int | None]:
        """The models this account can use, each with the most input it takes."""
        try:
            return {m.id: m.max_input_tokens async for m in self._client.models.list(limit=100)}
        except anthropic.APIError as error:
            raise _translate(error) from error

    async def stream(self, request: ModelRequest) -> AsyncGenerator[StreamEvent, None]:
        try:
            async with self._client.messages.stream(**to_params(request)) as stream:
                async for event in stream:
                    if event.type == "text":
                        yield TextDelta(text=event.text)
                    elif event.type == "thinking":
                        yield ThinkingDelta(text=event.thinking)
                reply = await stream.get_final_message()
        except anthropic.AnthropicError as error:
            raise _translate(error) from error
        except TypeError as error:  # the SDK raises this when it finds no credentials
            if "authentication" not in str(error):
                raise
            raise AuthError(_NO_CREDENTIALS) from error
        except ValueError as error:  # the SDK could not parse the tool arguments
            raise ProviderError(f"Unreadable reply from Anthropic: {error}") from error
        yield MessageDone(message=from_reply(reply, request))


def to_params(request: ModelRequest) -> dict[str, Any]:
    """Build the request. Equal requests must produce equal output, or caching breaks."""
    messages = _to_messages(request.messages, request.model.image_input)
    if messages:
        # Cache points: one after the tools and system prompt, one after the newest message.
        messages[-1]["content"][-1]["cache_control"] = _CACHE
    params: dict[str, Any] = {
        "model": request.model.id,
        "max_tokens": request.max_output_tokens or request.model.max_output_tokens,
        "messages": messages,
    }
    if request.system:
        params["system"] = [{"type": "text", "text": request.system, "cache_control": _CACHE}]
    if request.tools:
        params["tools"] = [
            {"name": t.name, "description": t.description, "input_schema": t.parameters}
            for t in request.tools
        ]
    if request.model.extra_body:
        params["extra_body"] = request.model.extra_body
    return params


def _to_messages(messages: list[Message], images: bool) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for message in messages:
        role = "assistant" if isinstance(message, AssistantMessage) else "user"
        blocks = _to_blocks(message, images)
        if not blocks:
            continue
        if result and result[-1]["role"] == role:
            # All results of one turn must share a single user message.
            result[-1]["content"].extend(blocks)
        else:
            result.append({"role": role, "content": blocks})
    for message in result:
        # Tool results must come first in a user message. Sorting keeps the order otherwise.
        message["content"].sort(key=lambda block: block["type"] != "tool_result")
    return result


def _image(image: ImageBlock) -> dict[str, Any]:
    return {
        "type": "image",
        "source": {"type": "base64", "media_type": image.mime_type, "data": image.data},
    }


def _to_blocks(message: Message, images: bool) -> list[dict[str, Any]]:
    if isinstance(message, UserMessage):
        pictures = [_image(image) for image in message.images] if images else []
        return [*pictures, {"type": "text", "text": message.text}]  # images first, as advised
    if isinstance(message, ToolResultMessage):
        result: dict[str, Any] = {
            "type": "tool_result",
            "tool_use_id": _safe_id(message.call_id),
            "content": message.text,
            "is_error": message.is_error,
        }
        if not (images and message.images):
            return [result]
        pictures = [_image(image) for image in message.images]
        if message.is_error:  # an error result may hold only text, so its images follow it
            label = {"type": "text", "text": caption(message)}
            return [result, label, *pictures]
        result["content"] = [{"type": "text", "text": message.text}, *pictures]
        return [result]
    blocks: list[dict[str, Any]] = []
    for block in message.content:
        if isinstance(block, TextBlock):
            if block.text.strip():
                blocks.append({"type": "text", "text": block.text})
        elif isinstance(block, ToolCall):
            blocks.append(
                {
                    "type": "tool_use",
                    "id": _safe_id(block.id),
                    "name": block.name,
                    "input": block.arguments,
                }
            )
        elif block.redacted:
            blocks.append({"type": "redacted_thinking", "data": block.signature})
        elif block.signature and block.api is None:  # no signature: another provider wrote it
            blocks.append(
                {"type": "thinking", "thinking": block.text, "signature": block.signature}
            )
    return blocks


def _safe_id(call_id: str) -> str:
    """Other vendors use characters in ids that Anthropic rejects."""
    return re.sub(r"[^a-zA-Z0-9_-]", "_", call_id)


def from_reply(reply: anthropic.types.Message, request: ModelRequest) -> AssistantMessage:
    content: list[ContentBlock] = []
    for block in reply.content:
        if block.type == "text":
            content.append(TextBlock(text=block.text))
        elif block.type == "thinking":
            content.append(ThinkingBlock(text=block.thinking, signature=block.signature))
        elif block.type == "redacted_thinking":
            content.append(ThinkingBlock(text="", signature=block.data, redacted=True))
        elif block.type == "tool_use":
            content.append(ToolCall(id=block.id, name=block.name, arguments=dict(block.input)))
    stop_reason = _STOP_REASONS.get(reply.stop_reason or "")
    if stop_reason is None:
        raise ProviderError(f"Anthropic stopped for an unsupported reason: {reply.stop_reason}")
    usage = Usage(
        input_tokens=reply.usage.input_tokens,
        cache_read_tokens=reply.usage.cache_read_input_tokens or 0,
        cache_write_tokens=reply.usage.cache_creation_input_tokens or 0,
        output_tokens=reply.usage.output_tokens,
    )
    usage.cost_usd = request.model.cost(usage)
    return AssistantMessage(
        content=content, stop_reason=stop_reason, usage=usage, model=reply.model
    )


def _translate(error: anthropic.AnthropicError) -> ProviderError:
    if isinstance(error, anthropic.APIConnectionError):
        return TransientError("Could not reach Anthropic")
    if isinstance(error, anthropic.CredentialsError):
        return AuthError(_NO_CREDENTIALS)
    if not isinstance(error, anthropic.APIStatusError):
        return ProviderError(f"Unexpected reply from Anthropic: {error}")
    detail = f"Anthropic error {error.status_code}: {error.api_message or error.type}"
    auth = ("authentication_error", "permission_error")
    if error.status_code in (401, 403) or error.type in auth:
        return AuthError("Anthropic rejected the credentials")
    if error.status_code == 413 or looks_like_overflow(error.api_message or ""):
        return ContextOverflowError(detail)
    # Errors that arrive mid-stream have status 200, so the type matters too.
    transient = ("rate_limit_error", "overloaded_error", "api_error", "timeout_error")
    if error.status_code in (408, 429) or error.status_code >= 500 or error.type in transient:
        return TransientError(detail)
    return ProviderError(detail)
