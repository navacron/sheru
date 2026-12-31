"""Any server that speaks OpenAI's Chat Completions API, including local ones."""

import json
from collections.abc import AsyncGenerator
from typing import Any
from uuid import uuid4

import openai

from .errors import (
    AuthError,
    ContextOverflowError,
    ProviderError,
    TransientError,
    looks_like_overflow,
)
from .local import normalize_base_url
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


class OpenAICompatProvider:
    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        *,
        max_tokens_field: str = "max_tokens",  # OpenAI itself wants max_completion_tokens
        max_retries: int = 4,
    ) -> None:
        # Always pass a key. Otherwise the SDK would read OPENAI_API_KEY from the environment
        # and send it to whatever server this is.
        self._client = openai.AsyncOpenAI(
            base_url=normalize_base_url(base_url),
            api_key=api_key or "not-needed",
            max_retries=max_retries,
        )
        self._max_tokens_field = max_tokens_field

    async def list_models(self) -> list[str]:
        """The model ids the server offers."""
        try:
            return [model.id for model in (await self._client.models.list()).data]
        except openai.OpenAIError as error:
            raise _translate(error) from error

    async def stream(self, request: ModelRequest) -> AsyncGenerator[StreamEvent, None]:
        reply = _Reply()
        params = to_params(request, self._max_tokens_field)
        try:
            async with await self._client.chat.completions.create(**params) as chunks:
                async for chunk in chunks:
                    for event in reply.add(chunk):
                        yield event
        except openai.OpenAIError as error:
            raise _translate(error) from error
        yield MessageDone(message=reply.finish(request))


def to_params(request: ModelRequest, max_tokens_field: str = "max_tokens") -> dict[str, Any]:
    """Build the request. Equal requests must produce equal output, or caching breaks."""
    messages: list[dict[str, Any]] = []
    if request.system:
        messages.append({"role": "system", "content": request.system})
    messages.extend(_to_messages(request.messages, request.model))
    limit = request.max_output_tokens or request.model.max_output_tokens
    params: dict[str, Any] = {
        "model": request.model.id,
        "messages": messages,
        "stream": True,
        "stream_options": {"include_usage": True},
        max_tokens_field: limit,
    }
    if request.tools:
        params["tools"] = [{"type": "function", "function": t.model_dump()} for t in request.tools]
    if body := _with_room(request.model.extra_body, limit):
        params["extra_body"] = body
    return params


THINKING_BUDGET = "thinking_token_budget"


def _with_room(body: dict[str, Any], limit: int) -> dict[str, Any]:
    """`body` with any thinking budget cut to leave a quarter of this reply for the answer.

    A summary or an advisor asks for a shorter reply than the model's own limit, which the
    budget was checked against. Without the cut, thinking could fill the whole reply.
    """
    budget = body.get(THINKING_BUDGET)
    if isinstance(budget, int) and budget > limit * 3 // 4:
        return body | {THINKING_BUDGET: max(1, limit * 3 // 4)}
    return body


def _to_messages(messages: list[Message], model: ModelProfile) -> list[dict[str, Any]]:
    """Tool messages hold only text here, so a turn's images follow its last result."""
    images = model.image_input
    result: list[dict[str, Any]] = []
    pending: list[dict[str, Any]] = []
    for message in messages:
        if pending and not isinstance(message, ToolResultMessage):
            result.append({"role": "user", "content": pending})
            pending = []
        if converted := _to_message(message, images, model.id):
            result.append(converted)
        if images and isinstance(message, ToolResultMessage) and message.images:
            pending.append(_text(caption(message)))
            pending.extend(map(_image_part, message.images))
    if pending:
        result.append({"role": "user", "content": pending})
    return result


def _image_part(image: ImageBlock) -> dict[str, Any]:
    url = f"data:{image.mime_type};base64,{image.data}"
    return {"type": "image_url", "image_url": {"url": url}}


def _text(text: str) -> dict[str, Any]:
    return {"type": "text", "text": text}


def _to_message(message: Message, images: bool, model_id: str) -> dict[str, Any] | None:
    if isinstance(message, UserMessage):
        if not (images and message.images):
            return {"role": "user", "content": message.text}
        return {"role": "user", "content": [*map(_image_part, message.images), _text(message.text)]}
    if isinstance(message, ToolResultMessage):
        # This API has no error flag, so the text has to say it.
        text = f"Error: {message.text}" if message.is_error else message.text
        return {"role": "tool", "tool_call_id": message.call_id, "content": text}
    result: dict[str, Any] = {"role": "assistant", "content": message.text}
    if message.tool_calls:
        result["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
            }
            for call in message.tool_calls
        ]
    # Thinking goes back in the field it came in, as Pi does. Chat templates such as Qwen's show
    # the model its reasoning since the last user message. Without it, the model sees turns with
    # no thinking, copies them and stops planning: in tier 1b it thought on 9% of turns, not 72%.
    # After a switch, another model's thinking is left out.
    for block in message.content:
        if (
            isinstance(block, ThinkingBlock)
            and block.field
            and block.text
            and block.model == model_id
        ):
            result[block.field] = result.get(block.field, "") + block.text
    return result if message.text or message.tool_calls else None


class _PartialCall:
    def __init__(self, index: int, call_id: str | None) -> None:
        self.index = index
        self.id = call_id
        self.name = ""
        self.json = ""

    def finish(self) -> ToolCall:
        call = ToolCall(id=self.id or f"call_{uuid4().hex[:12]}", name=self.name, arguments={})
        try:
            arguments = json.loads(self.json or "{}")
        except json.JSONDecodeError as error:
            call.parse_error = f"Arguments are not valid JSON: {error}"
            return call
        if isinstance(arguments, dict):
            call.arguments = arguments
        else:
            call.parse_error = "Arguments must be a JSON object"
        return call


class _Reply:
    """Collects streamed chunks into one message."""

    def __init__(self) -> None:
        self.text = ""
        self.thinking = ""
        self.thinking_field: str | None = None
        self.calls: list[_PartialCall] = []
        self.finish_reason: str | None = None
        self.usage: Any = None
        self.model: str | None = None

    def add(self, chunk: Any) -> list[StreamEvent]:
        self.model = chunk.model or self.model
        self.usage = chunk.usage or self.usage
        events: list[StreamEvent] = []
        for choice in chunk.choices or []:
            self.finish_reason = choice.finish_reason or self.finish_reason
            delta = choice.delta
            if delta is None:
                continue
            extra = delta.model_extra or {}
            for field in ("reasoning_content", "reasoning"):
                thinking = extra.get(field)
                if isinstance(thinking, str) and thinking:
                    break
            if isinstance(thinking, str) and thinking:
                self.thinking_field = self.thinking_field or field
                self.thinking += thinking
                events.append(ThinkingDelta(text=thinking))
            if delta.content:
                self.text += delta.content
                events.append(TextDelta(text=delta.content))
            for part in delta.tool_calls or []:
                self._add_call(part)
        return events

    def _add_call(self, part: Any) -> None:
        call = next((c for c in reversed(self.calls) if c.index == part.index), None)
        # Some servers send every call with index 0, so a new id also starts a new call.
        if call is None or (part.id and call.id and part.id != call.id):
            call = _PartialCall(part.index, part.id)
            self.calls.append(call)
        call.id = call.id or part.id
        if part.function:
            call.name = call.name or part.function.name or ""
            call.json += part.function.arguments or ""

    def finish(self, request: ModelRequest) -> AssistantMessage:
        if self.finish_reason is None:
            raise TransientError("The server closed the stream before the reply was complete")
        content: list[ContentBlock] = []
        if self.thinking:
            content.append(
                ThinkingBlock(text=self.thinking, field=self.thinking_field, model=request.model.id)
            )
        if self.text:
            content.append(TextBlock(text=self.text))
        content.extend(call.finish() for call in self.calls)
        return AssistantMessage(
            content=content,
            stop_reason=self._stop_reason(),
            usage=self._usage(request.model),
            model=self.model or request.model.id,
        )

    def _stop_reason(self) -> StopReason:
        if self.finish_reason == "length":
            return "length"
        if self.finish_reason == "content_filter":
            return "refusal"
        return "tool_calls" if self.calls else "stop"  # some servers say "stop" for both

    def _usage(self, model: ModelProfile) -> Usage:
        if self.usage is None:
            return Usage()
        details = self.usage.prompt_tokens_details
        cached = (details and details.cached_tokens) or 0
        written = (details and details.cache_write_tokens) or 0
        usage = Usage(
            input_tokens=max(0, (self.usage.prompt_tokens or 0) - cached - written),
            cache_read_tokens=cached,
            cache_write_tokens=written,
            output_tokens=self.usage.completion_tokens or 0,
        )
        reported = (self.usage.model_extra or {}).get("cost")  # OpenRouter
        usage.cost_usd = reported if isinstance(reported, int | float) else model.cost(usage)
        return usage


def _translate(error: openai.OpenAIError) -> ProviderError:
    if isinstance(error, openai.APIConnectionError):
        return TransientError("Could not reach the model server. Is it running?")
    if isinstance(error, openai.AuthenticationError):
        return AuthError("The model server rejected the API key")  # its message may echo the key
    if isinstance(error, openai.PermissionDeniedError):
        return AuthError(f"The model server refused the request: {error.message}")
    if not isinstance(error, openai.APIError):
        return ProviderError(str(error))
    status = getattr(error, "status_code", None)
    detail = f"Model server error {status or 'in stream'}: {error.message}"
    if error.code == "context_length_exceeded" or status == 413:
        return ContextOverflowError(detail)
    if status != 429 and looks_like_overflow(error.message):
        return ContextOverflowError(detail)
    if status is None or status in (408, 409, 429) or status >= 500:
        return TransientError(detail)
    return ProviderError(detail)
