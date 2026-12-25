"""Shared by the chapter tests: a scripted stand-in for the OpenAI client. No model needed."""

import copy
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from openai.types.chat import ChatCompletionChunk, ChatCompletionMessage


def call(name: str, **arguments) -> dict:
    return {"name": name, "arguments": json.dumps(arguments)}


class FakeClient:
    """Each script item is one reply: a string, or a list of tool calls made with `call`."""

    def __init__(self, *script) -> None:
        self.script = list(script)
        self.requests: list[dict] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **request):
        self.requests.append(copy.deepcopy(request))
        item = self.script.pop(0)
        text = item if isinstance(item, str) else None
        calls = [
            {"index": i, "id": f"call_{len(self.requests)}_{i}", "type": "function", "function": f}
            for i, f in enumerate([] if text is not None else item)
        ]
        if request.get("stream"):
            return self._chunks(text, calls)
        message = ChatCompletionMessage.model_validate(
            {"role": "assistant", "content": text, "tool_calls": calls or None}
        )
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    def _chunks(self, text, calls):
        """Split text into characters, and tool arguments in half, as a real server might."""
        for char in text or "":
            yield self._chunk({"content": char})
        for c in calls:
            arguments = c["function"]["arguments"]
            half = len(arguments) // 2
            yield self._chunk(
                {"tool_calls": [c | {"function": c["function"] | {"arguments": arguments[:half]}}]}
            )
            rest = {"index": c["index"], "function": {"arguments": arguments[half:]}}
            yield self._chunk({"tool_calls": [rest]})
        yield self._chunk({}, finish="tool_calls" if calls else "stop")

    def _chunk(self, delta: dict, finish: str | None = None) -> ChatCompletionChunk:
        return ChatCompletionChunk.model_validate(
            {
                "id": "x",
                "object": "chat.completion.chunk",
                "created": 0,
                "model": "fake",
                "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
            }
        )


class AsyncFakeClient(FakeClient):
    """The same script, for chapters that use AsyncOpenAI."""

    def __init__(self, *script) -> None:
        super().__init__(*script)
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create_async))

    async def _create_async(self, **request):
        return AsyncChunks(self._create(**request))


class AsyncChunks:
    """Chunks that arrive with `async for`, inside `async with`, like the library's AsyncStream."""

    def __init__(self, chunks) -> None:
        self.chunks = iter(chunks)
        self.closed = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *error) -> None:
        self.closed = True

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self.chunks)
        except StopIteration:
            raise StopAsyncIteration from None


@pytest.fixture
def agent(request):
    """The agent.py that sits next to the test."""
    path = Path(request.path).with_name("agent.py")
    spec = importlib.util.spec_from_file_location(f"{path.parent.name}_agent", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def fake():
    return FakeClient


@pytest.fixture(name="call")
def call_fixture():
    return call


@pytest.fixture
def afake():
    return AsyncFakeClient
