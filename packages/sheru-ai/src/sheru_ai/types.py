"""The messages, tools and stream events that every provider shares."""

from collections.abc import AsyncGenerator
from typing import Any, Literal, Protocol

from pydantic import BaseModel, Field


class TextBlock(BaseModel):
    type: Literal["text"] = "text"
    text: str


class ThinkingBlock(BaseModel):
    """The model's reasoning. `signature` is opaque and goes back to its provider unchanged."""

    type: Literal["thinking"] = "thinking"
    text: str
    signature: str | None = None
    redacted: bool = False  # the provider hid the text; `signature` holds its encrypted form
    # The field an OpenAI-compatible server streamed it in, such as reasoning_content, and so
    # where it goes back. None for other providers, whose blocks this API does not send.
    field: str | None = None
    # The model it was asked of. Only that model gets it back: another one would read it as part
    # of the visible reply, as Pi's transformMessages notes.
    model: str | None = None
    # "responses" for OpenAI's Responses API, whose `signature` is an encrypted reasoning item.
    # Other APIs cannot read it, so only that provider sends it back.
    api: str | None = None


ImageType = Literal["image/png", "image/jpeg", "image/gif", "image/webp"]


class ImageBlock(BaseModel):
    type: Literal["image"] = "image"
    mime_type: ImageType
    data: str  # base64


class ToolCall(BaseModel):
    type: Literal["tool_call"] = "tool_call"
    id: str
    name: str
    arguments: dict[str, Any]
    parse_error: str | None = None  # set when the model sent invalid JSON


class Usage(BaseModel):
    """Token counts for one request. The three input counts do not overlap."""

    input_tokens: int = 0  # not served from cache
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float | None = None  # None means unknown, never zero

    @property
    def total_input(self) -> int:
        return self.input_tokens + self.cache_read_tokens + self.cache_write_tokens


StopReason = Literal["stop", "tool_calls", "length", "refusal"]
ContentBlock = TextBlock | ThinkingBlock | ToolCall


class UserMessage(BaseModel):
    role: Literal["user"] = "user"
    text: str
    images: list[ImageBlock] = []  # attached by the user; sent only with image_input


class AssistantMessage(BaseModel):
    role: Literal["assistant"] = "assistant"
    content: list[ContentBlock]
    stop_reason: StopReason
    usage: Usage = Field(default_factory=Usage)
    model: str

    @property
    def text(self) -> str:
        return "".join(b.text for b in self.content if isinstance(b, TextBlock))

    @property
    def tool_calls(self) -> list[ToolCall]:
        return [b for b in self.content if isinstance(b, ToolCall)]


class ToolResultMessage(BaseModel):
    role: Literal["tool"] = "tool"
    call_id: str
    tool_name: str
    text: str
    is_error: bool = False
    images: list[ImageBlock] = []  # sent only to models with image_input


Message = UserMessage | AssistantMessage | ToolResultMessage


def caption(result: ToolResultMessage) -> str:
    """Text to put before a result's images when they must travel apart from it.

    The first line of the result names the file for `read`, so several images stay distinct.
    """
    first = result.text.split("\n", 1)[0][:200]
    return f"Images from the {result.tool_name} result ({first}):"


class ToolSpec(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any]  # JSON Schema


class ModelProfile(BaseModel):
    """What Sheru needs to know about a model. Server quirks belong here, not in code."""

    id: str
    context_window: int
    max_output_tokens: int
    max_parallel_requests: int = 4  # 1 for local models
    image_input: bool = False  # the model accepts images
    extra_body: dict[str, Any] = {}  # passed through to the server
    input_price: float | None = None  # USD per million tokens
    cache_read_price: float | None = None
    cache_write_price: float | None = None
    output_price: float | None = None

    def cost(self, usage: Usage) -> float | None:
        """Price a request, or None if a price that applies is unknown."""
        parts = [
            (usage.input_tokens, self.input_price),
            (usage.cache_read_tokens, self.cache_read_price),
            (usage.cache_write_tokens, self.cache_write_price),
            (usage.output_tokens, self.output_price),
        ]
        if self.input_price is None or any(n and price is None for n, price in parts):
            return None
        return sum(n * (price or 0) for n, price in parts) / 1_000_000


class ModelRequest(BaseModel):
    model: ModelProfile
    system: str
    messages: list[Message]
    tools: list[ToolSpec] = []
    max_output_tokens: int | None = None


class TextDelta(BaseModel):
    type: Literal["text_delta"] = "text_delta"
    text: str


class ThinkingDelta(BaseModel):
    type: Literal["thinking_delta"] = "thinking_delta"
    text: str


class MessageDone(BaseModel):
    type: Literal["message_done"] = "message_done"
    message: AssistantMessage


StreamEvent = TextDelta | ThinkingDelta | MessageDone


class Provider(Protocol):
    def stream(self, request: ModelRequest) -> AsyncGenerator[StreamEvent, None]:
        """Yield deltas, then exactly one MessageDone, or raise a ProviderError."""
        ...


def without_thinking(messages: list[Message]) -> list[Message]:
    """Remove thinking blocks. Needed after editing history.

    Some providers sign each thinking block together with everything before it, and reject the
    block if any of that has changed.
    """
    result: list[Message] = []
    for message in messages:
        if isinstance(message, AssistantMessage):
            kept = [b for b in message.content if not isinstance(b, ThinkingBlock)]
            if len(kept) != len(message.content):
                message = message.model_copy(update={"content": kept})
        result.append(message)
    return result
