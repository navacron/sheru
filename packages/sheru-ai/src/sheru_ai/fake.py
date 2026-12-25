"""A scripted provider, for tests that need no model."""

from collections.abc import AsyncGenerator

from .types import (
    AssistantMessage,
    ContentBlock,
    MessageDone,
    ModelRequest,
    StopReason,
    StreamEvent,
    TextBlock,
    TextDelta,
    ThinkingBlock,
    ThinkingDelta,
    ToolCall,
    Usage,
)


def reply(*content: str | ContentBlock, stop_reason: StopReason | None = None) -> AssistantMessage:
    """Build an assistant message. Plain strings become text."""
    blocks = [TextBlock(text=c) if isinstance(c, str) else c for c in content]
    has_calls = any(isinstance(b, ToolCall) for b in blocks)
    return AssistantMessage(
        content=blocks,
        stop_reason=stop_reason or ("tool_calls" if has_calls else "stop"),
        usage=Usage(input_tokens=10, output_tokens=5),
        model="fake",
    )


class FakeProvider:
    """Plays back a script, one item per request. An exception in the script is raised."""

    def __init__(self, *script: AssistantMessage | Exception) -> None:
        self._script = list(script)
        self.requests: list[ModelRequest] = []

    async def stream(self, request: ModelRequest) -> AsyncGenerator[StreamEvent, None]:
        self.requests.append(request.model_copy(deep=True))
        if not self._script:
            raise AssertionError("FakeProvider received more requests than its script covers")
        item = self._script.pop(0)
        if isinstance(item, Exception):
            raise item
        for block in item.content:
            if isinstance(block, TextBlock):
                yield TextDelta(text=block.text)
            elif isinstance(block, ThinkingBlock):
                yield ThinkingDelta(text=block.text)
        yield MessageDone(message=item)
