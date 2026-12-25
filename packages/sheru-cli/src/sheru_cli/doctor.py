"""`sheru doctor`: is this model server fit to run an agent?"""

import base64
import struct
import time
import zlib
from collections.abc import Callable
from contextlib import aclosing

from sheru_ai import (
    AssistantMessage,
    ImageBlock,
    Message,
    MessageDone,
    ModelRequest,
    OpenAICompatProvider,
    ProviderError,
    ToolCall,
    ToolResultMessage,
    ToolSpec,
    UserMessage,
)

from .config import Resolved

TOOL = ToolSpec(
    name="add",
    description="Add two integers.",
    parameters={
        "type": "object",
        "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
        "required": ["a", "b"],
    },
)
READ_TOOL = ToolSpec(
    name="read",
    description="Read a file.",
    parameters={"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
)
CODE_WORD = "PELICAN-42"


def solid_png(width: int, height: int, rgb: tuple[int, int, int]) -> bytes:
    """A one-colour PNG, built by hand so doctor needs no image library."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    rows = b"".join(b"\0" + bytes(rgb) * width for _ in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


async def ask(
    resolved: Resolved,
    text: str,
    tools: list[ToolSpec] | None = None,
    history: list[Message] | None = None,
) -> AssistantMessage:
    assert resolved.model is not None
    request = ModelRequest(
        model=resolved.model,
        system="You are a helpful assistant.",
        messages=[UserMessage(text=text), *(history or [])],
        tools=tools or [],
        max_output_tokens=1024,
    )
    async with aclosing(resolved.provider.stream(request)) as stream:
        async for event in stream:
            if isinstance(event, MessageDone):
                return event.message
    raise ProviderError("The stream ended without a message")


async def run_checks(resolved: Resolved, say: Callable[[bool | None, str, str], None]) -> bool:
    """Run each check in order. `say(passed, name, detail)`; passed None means information only."""
    assert resolved.model is not None
    model = resolved.model

    # 1. The endpoint responds and the model exists.
    if isinstance(resolved.provider, OpenAICompatProvider):
        try:
            names = await resolved.provider.list_models()
        except ProviderError as error:
            say(False, "Endpoint", f"{error}. Start the server, or check its URL")
            return False
        if model.id not in names:
            say(False, "Endpoint", f"No model {model.id!r}. The server offers: {', '.join(names)}")
            return False
        say(True, "Endpoint", f"{model.id} is available")

    # 2. A plain request returns text.
    try:
        reply = await ask(resolved, "Reply with just the word: ready")
    except ProviderError as error:
        say(False, "Plain request", str(error))
        return False
    if not reply.text.strip():
        say(False, "Plain request", "The reply had no text. Check the model's chat template")
        return False
    say(True, "Plain request", repr(reply.text.strip()[:60]))

    # 3. A request with one tool returns a real tool call, 5 times out of 5.
    good = 0
    for _ in range(5):
        try:
            reply = await ask(resolved, "Use the add tool to add 17 and 25.", [TOOL])
        except ProviderError:
            continue
        calls = reply.tool_calls
        if calls and calls[0].name == "add" and calls[0].arguments == {"a": 17, "b": 25}:
            good += 1
    ok = good == 5
    hint = "" if ok else ". Try another model, or enable tool calling on the server"
    say(ok, "Tool calls", f"{good} of 5 correct{hint}")
    passed = ok

    # 4. The context is as large as configured. Hosted models are skipped: this costs real money.
    if resolved.paid:
        say(None, "Context size", f"skipped for a paid model (configured {model.context_window:,})")
    else:
        passed &= await check_context(resolved, say)

    # 5. A repeated prompt is faster or reports cached tokens. Information only.
    prompt = "Summarize in one sentence: " + "The quick brown fox jumps over the lazy dog. " * 100
    times = []
    for _ in range(2):
        started = time.monotonic()
        reply = await ask(resolved, prompt)
        times.append(time.monotonic() - started)
    cached = reply.usage.cache_read_tokens
    detail = f"{cached:,} cached tokens" if cached else f"{times[0]:.1f}s, then {times[1]:.1f}s"
    say(None, "Prompt cache", detail)

    # 6. A small image is described correctly. Information only.
    say(None, "Image input", await check_images(resolved))
    return passed


async def check_images(resolved: Resolved) -> str:
    """Send a red square as a `read` result, with images on whatever the profile says."""
    assert resolved.model is not None
    configured = resolved.model.image_input
    trial = Resolved(
        resolved.provider_name,
        resolved.provider,
        resolved.model.model_copy(update={"image_input": True}),
        resolved.paid,
    )
    call = ToolCall(id="call_1", name="read", arguments={"path": "swatch.png"})
    data = base64.b64encode(solid_png(64, 64, (220, 20, 20))).decode()
    history: list[Message] = [
        AssistantMessage(content=[call], stop_reason="tool_calls", model=resolved.model.id),
        ToolResultMessage(
            call_id="call_1",
            tool_name="read",
            text="Image swatch.png [image/png, 0 KB]",
            images=[ImageBlock(mime_type="image/png", data=data)],
        ),
    ]
    question = "Read swatch.png, then answer with one word: what colour is it?"
    try:
        reply = await ask(trial, question, [READ_TOOL], history)
    except ProviderError as error:
        sees = False
        detail = f"the server refused an image ({error})"
    else:
        sees = "red" in reply.text.lower()
        detail = "the model named the colour" if sees else f"the model answered {reply.text[:40]!r}"
    if sees and not configured:
        return f"{detail}. Set image_input = true for this model to use it"
    if not sees and configured:
        return f"{detail}, but image_input is on. Turn it off for this model"
    return f"{detail}; image_input is {'on' if configured else 'off'}"


async def check_context(resolved: Resolved, say: Callable[[bool | None, str, str], None]) -> bool:
    """Fill most of the window and see whether the start survives. Servers often cut silently."""
    assert resolved.model is not None
    window = resolved.model.context_window
    filler_tokens = int(window * 0.75)
    filler = "lorem ipsum dolor sit amet " * (filler_tokens // 6)  # about 6 tokens each
    text = f"The code word is {CODE_WORD}. Remember it.\n\n{filler}\n\nWhat was the code word?"
    try:
        reply = await ask(resolved, text)
    except ProviderError as error:
        say(False, "Context size", f"{error}. Lower context_window to what the server allows")
        return False
    seen = reply.usage.total_input
    if CODE_WORD not in reply.text or (seen and seen < filler_tokens * 0.8):
        say(
            False,
            "Context size",
            f"configured {window:,}, but the start of a {filler_tokens:,}-token prompt was lost "
            f"(the server saw {seen:,}). Raise the server's context length, "
            "or lower context_window",
        )
        return False
    say(
        True,
        "Context size",
        f"a {seen or filler_tokens:,}-token prompt fit (configured {window:,})",
    )
    return True
