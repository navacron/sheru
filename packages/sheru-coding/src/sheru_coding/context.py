"""Keep the conversation inside the model's context window.

Three steps, cheapest first (spec 04, "Context"):

1. **Cap each result** as it arrives, to one eighth of the usable context.
2. **Elide old results** when the conversation passes the limit: each tool result older than the
   recent window becomes one line, such as `[read src/app.py: 412 lines elided]`. No model call.
3. **Summarize** if it is still above 60% of the limit: the model writes a summary of the older
   part under fixed headings, and a later compaction updates that summary.

Changing old messages invalidates the provider's prompt cache, so steps 2 and 3 happen rarely and
in one batch, never a little each turn. Sizes are guessed from characters, which runs low for
code and JSON in some tokenizers (Qwen's by about a third), so the manager learns the ratio from
the server's counts. Without it, elision freed too little, the next request was too long again,
and the cache was lost every second turn (tier 1b, `path-tracing`: 94 times in 198 turns).
"""

import json
import os
import tempfile
from collections.abc import Awaitable, Callable
from contextlib import aclosing
from dataclasses import dataclass
from pathlib import Path

from sheru_agent import Hooks, ToolOutput
from sheru_ai import (
    AssistantMessage,
    ImageBlock,
    Message,
    MessageDone,
    ModelProfile,
    ModelRequest,
    Provider,
    ProviderError,
    TextBlock,
    ThinkingBlock,
    ToolCall,
    ToolResultMessage,
    Usage,
    UserMessage,
)

CHARS_PER_TOKEN = 4  # a rough rule that holds for English and code in most tokenizers
IMAGE_TOKENS = 1_600  # about what Claude charges for a large image
ELIDED = "elided]"
SUMMARY_HEADER = "[Summary of the conversation so far, written when it grew too long]"
HEADINGS = [
    "Goal",
    "Constraints",
    "Done",
    "In progress",
    "Decisions",
    "Next steps",
    "Files touched",
]
SUMMARIZER = (
    "You summarize a coding agent's conversation so that it can continue the work without the "
    "original messages. Be specific: name files, functions, commands, errors and numbers. Leave "
    "out anything that no longer matters. Use exactly these headings, as Markdown, each with "
    "short bullet points or 'None': " + ", ".join(HEADINGS) + "."
)
MAX_PART = 4_000  # characters of any one message shown to the summarizer
SPILL = Path(tempfile.gettempdir())  # where whole outputs of cut results go, one private file each
MAX_RATIO = 3.0  # the most server tokens per estimated token the manager will believe


@dataclass(frozen=True)
class Budget:
    """The limits for one model, in tokens, as spec 04 defines them."""

    context_window: int
    max_output_tokens: int

    @property
    def reserve(self) -> int:
        """Room kept for the reply."""
        return min(self.max_output_tokens, 16_384, self.context_window // 4)

    @property
    def usable(self) -> int:
        return self.context_window - self.reserve

    @property
    def recent(self) -> int:
        """The newest part of the conversation, which is never elided or summarized."""
        return min(20_000, self.usable // 3)

    @property
    def summarize_above(self) -> int:
        return self.usable * 6 // 10

    @property
    def result_chars(self) -> int:
        """The most one tool result may hold: an eighth of the usable context."""
        return self.usable // 8 * CHARS_PER_TOKEN


# --- Measuring ------------------------------------------------------------------------------


def size(message: Message) -> int:
    """An estimate of a message's tokens, from its characters."""
    images: list[ImageBlock] = []
    if isinstance(message, UserMessage | ToolResultMessage):
        chars, images = len(message.text), message.images
    else:
        chars = 0
        for block in message.content:
            if isinstance(block, TextBlock | ThinkingBlock):
                chars += len(block.text)
            elif isinstance(block, ToolCall):
                chars += len(block.name) + len(json.dumps(block.arguments))
    return chars // CHARS_PER_TOKEN + len(images) * IMAGE_TOKENS + 4


def reported(message: AssistantMessage) -> int:
    """The tokens the provider counted for the request that produced `message`, and its reply."""
    u = message.usage
    return u.input_tokens + u.cache_read_tokens + u.cache_write_tokens + u.output_tokens


def estimate(messages: list[Message], fixed: int, *, trust_usage: bool = True) -> int:
    """Tokens the next request will take. `fixed` is the system prompt and tools.

    The provider's last count is exact for everything up to that reply, so only newer messages
    are estimated. After history was edited that count is stale, so pass `trust_usage=False`.
    """
    if trust_usage:
        for index in range(len(messages) - 1, -1, -1):
            message = messages[index]
            if isinstance(message, AssistantMessage) and reported(message):
                return reported(message) + sum(size(m) for m in messages[index + 1 :])
    return fixed + sum(size(m) for m in messages)


def without_counts(messages: list[Message]) -> list[Message]:
    """Clear the provider's counts on replies kept after an edit. Each counted the history as
    it was, so trusting one would make a shortened conversation still look full, and every
    request would shorten it again. A new reply brings an exact count. Totals are kept
    elsewhere: the CLI and sessions add usage up as each turn ends."""
    return [
        m.model_copy(update={"usage": Usage()}) if isinstance(m, AssistantMessage) else m
        for m in messages
    ]


# --- Step 2: eliding old results -------------------------------------------------------------


def recent_start(messages: list[Message], keep: int) -> int:
    """The index where the newest `keep` tokens begin, moved back so a call and its result are
    never split: the recent part starts with a user or assistant message."""
    total, start = 0, len(messages)
    while start > 0 and total + size(messages[start - 1]) <= keep:
        start -= 1
        total += size(messages[start])
    # Results at the very end have not been seen yet: the model asked for them and is waiting.
    # Keep them whole, with their call. Once it has replied, they are old like any other.
    if messages and isinstance(messages[-1], ToolResultMessage):
        asked = [
            i for i, m in enumerate(messages) if isinstance(m, AssistantMessage) and m.tool_calls
        ]
        start = min(start, asked[-1]) if asked else start
    while 0 < start < len(messages) and isinstance(messages[start], ToolResultMessage):
        start -= 1  # take in the assistant message that made the call
    return max(start, 0)


def describe(call: ToolCall | None, result: ToolResultMessage) -> str:
    """One line in place of an old result, saying what it was."""
    target = ""
    if call is not None:
        value = call.arguments.get("path") or call.arguments.get("command") or ""
        target = " " + " ".join(str(value).split())[:80]
    lines = result.text.count("\n") + 1
    images = f" and {len(result.images)} image(s)" if result.images else ""
    return f"[{result.tool_name}{target}: {lines} lines{images} {ELIDED}"


def elide(messages: list[Message], keep: int) -> list[Message]:
    """Replace each tool result before the newest `keep` tokens with one line."""
    calls = {
        call.id: call for m in messages if isinstance(m, AssistantMessage) for call in m.tool_calls
    }
    start = recent_start(messages, keep)
    result: list[Message] = []
    for index, message in enumerate(messages):
        if (
            index < start
            and isinstance(message, ToolResultMessage)
            and not message.text.endswith(ELIDED)
        ):
            text = describe(calls.get(message.call_id), message)
            message = message.model_copy(update={"text": text, "images": []})
        result.append(message)
    return result


# --- Step 3: summarizing ---------------------------------------------------------------------


def clip(text: str, limit: int = MAX_PART) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    return f"{text[:half]}\n[... {len(text) - limit} characters left out ...]\n{text[-half:]}"


def transcript(messages: list[Message], part: int = MAX_PART) -> str:
    """The conversation as plain text, for the summarizer: each message cut to `part`."""
    parts = []
    for message in messages:
        if isinstance(message, UserMessage):
            parts.append(f"## User\n{clip(message.text, part)}")
        elif isinstance(message, ToolResultMessage):
            parts.append(f"## Result of {message.tool_name}\n{clip(message.text, part)}")
        else:
            texts = [b.text for b in message.content if isinstance(b, TextBlock)]
            calls = [f"{c.name} {json.dumps(c.arguments)}" for c in message.tool_calls]
            body = "\n".join([*texts, *(f"Called {c}" for c in calls)])
            parts.append(f"## Assistant\n{clip(body, part)}")
    return "\n\n".join(parts)


def is_summary(message: Message) -> bool:
    return isinstance(message, UserMessage) and message.text.startswith(SUMMARY_HEADER)


async def summarize(
    provider: Provider, model: ModelProfile, older: list[Message], room: int, focus: str = ""
) -> str | None:
    """Ask the model for a summary of `older`. None if it failed or was cut off: then the
    original messages stay, as spec 04 requires."""
    previous = ""
    if older and is_summary(older[0]):
        previous = older[0].text.removeprefix(SUMMARY_HEADER).strip()  # type: ignore[union-attr]
        older = older[1:]
    text = transcript(older)
    text = clip(text, max(room * CHARS_PER_TOKEN, 4_000))
    task = "Summarize this conversation."
    if previous:
        task = (
            "Here is the summary written earlier, then the conversation since. Update the "
            f"summary to cover both.\n\n# Earlier summary\n\n{previous}"
        )
    if focus:
        task += f" Keep in particular what matters for this: {focus}"
    request = ModelRequest(
        model=model,
        system=SUMMARIZER,
        messages=[UserMessage(text=f"{task}\n\n# Conversation\n\n{text}")],
        max_output_tokens=min(4_096, Budget(model.context_window, model.max_output_tokens).reserve),
    )
    try:
        async with aclosing(provider.stream(request)) as stream:
            async for event in stream:
                if isinstance(event, MessageDone):
                    reply = event.message
                    if reply.stop_reason != "stop" or not reply.text.strip():
                        return None
                    return reply.text.strip()
    except ProviderError:
        return None
    return None


def with_summary(summary: str, recent: list[Message]) -> list[Message]:
    """The summary as the first user message, followed by the recent part."""
    text = f"{SUMMARY_HEADER}\n\n{summary}"
    if recent and isinstance(recent[0], UserMessage):  # two user messages in a row: join them
        first = recent[0]
        return [first.model_copy(update={"text": f"{text}\n\n{first.text}"}), *recent[1:]]
    return [UserMessage(text=text), *recent]


# --- The hook --------------------------------------------------------------------------------

Notify = Callable[[str], Awaitable[None]]


async def _quiet(text: str) -> None:
    pass


class ContextManager(Hooks):
    """Caps results, and shortens the conversation before a request that would not fit."""

    def __init__(
        self,
        provider: Provider,
        model: ModelProfile,
        fixed: int,
        *,
        summaries: bool = True,
        notify: Notify = _quiet,
        spill: Path | None = SPILL,
    ) -> None:
        self.provider = provider
        self.model = model
        self.budget = Budget(model.context_window, model.max_output_tokens)
        self.fixed = fixed  # tokens of the system prompt and tool definitions
        self.summaries = summaries
        self.notify = notify
        self.ratio = 1.0  # the server's tokens per estimated token, learned from its counts
        self.spill = spill  # where whole outputs go when they are cut; None keeps none

    def learn(self, messages: list[Message]) -> None:
        """Compare the server's last count with the guess from characters for the same
        messages, and keep the ratio for sizing what elision and summaries leave."""
        for index in range(len(messages) - 1, -1, -1):
            message = messages[index]
            if isinstance(message, AssistantMessage) and reported(message):
                guess = estimate(messages[: index + 1], self.fixed, trust_usage=False)
                if guess >= 1_000:  # too small a sample says little
                    self.ratio = min(max(reported(message) / guess, 1.0), MAX_RATIO)
                return

    def guess(self, messages: list[Message]) -> int:
        """Tokens of `messages` from their characters, scaled by the learned ratio."""
        return int(estimate(messages, self.fixed, trust_usage=False) * self.ratio)

    async def after_tool(self, call: ToolCall, output: ToolOutput) -> ToolOutput:
        limit = self.budget.result_chars
        if len(output.text) <= limit:
            return output
        # As in Pi, the whole output is kept in a file, so the model can search it with `rg`
        # or read parts of it instead of running the command again.
        where = self.keep_whole(call, output.text)
        # For commands the end matters most: that is where errors and exit codes are.
        size = len(output.text)
        if call.name == "bash":
            text = f"[First {size - limit} characters cut{where}]\n{output.text[-limit:]}"
        else:
            text = f"{output.text[:limit]}\n[Cut at {limit} of {size} characters{where}]"
        return output.model_copy(update={"text": text})

    def keep_whole(self, call: ToolCall, text: str) -> str:
        """Write `text` to a file and say where, or say nothing if that fails."""
        if self.spill is None:
            return ""
        try:
            # mkstemp creates a new file only its owner can read: output may hold secrets.
            name = "".join(c for c in call.id if c.isalnum())[-24:]
            handle, where = tempfile.mkstemp(
                prefix=f"sheru-{call.name}-{name}-", suffix=".txt", dir=self.spill
            )
            with os.fdopen(handle, "w", encoding="utf-8") as file:
                file.write(text)
            path = Path(where)
        except OSError:
            return ""
        return f"; the whole output is in {path}"

    async def before_request(self, messages: list[Message]) -> list[Message]:
        self.learn(messages)
        if estimate(messages, self.fixed) <= self.budget.usable:
            return messages
        return await self.shorten(messages, self.budget.recent)

    async def on_overflow(self, messages: list[Message]) -> list[Message] | None:
        """The provider counted more than we estimated: shorten harder."""
        shorter = await self.shorten(messages, self.budget.recent // 2, force=True)
        return None if shorter == messages else shorter

    def use(self, provider: Provider, model: ModelProfile, fixed: int) -> None:
        """Work for another model, as after /model."""
        self.provider, self.model, self.fixed = provider, model, fixed
        self.budget = Budget(model.context_window, model.max_output_tokens)

    async def compact(self, messages: list[Message], focus: str = "") -> list[Message]:
        """Summarize now, as /compact asks: everything but the most recent part."""
        self.learn(messages)
        conversation = int(estimate(messages, 0, trust_usage=False) * self.ratio)
        keep = min(self.budget.recent, conversation // 4)
        return await self.shorten(messages, keep, force=True, focus=focus)

    async def shorten(
        self, messages: list[Message], keep: int, force: bool = False, focus: str = ""
    ) -> list[Message]:
        keep = int(keep / self.ratio)  # `keep` is in server tokens; elide counts characters
        result = elide(messages, keep)
        # Both from characters, scaled: the server's count is only known for the old messages.
        after = self.guess(result)
        if result != messages:  # with nothing to elide, `after` still decides on a summary
            before = self.guess(messages)
            await self.notify(
                f"Context: old tool results elided, about {before:,} → {after:,} tokens"
            )
        if self.summaries and (force or after > self.budget.summarize_above):
            start = recent_start(result, keep)
            if start > 0:
                room = self.budget.usable - self.budget.reserve
                summary = await summarize(self.provider, self.model, result[:start], room, focus)
                if summary is None:
                    await self.notify("Context: the summary failed, so the messages were kept")
                else:
                    result = with_summary(summary, result[start:])
                    now = self.guess(result)
                    await self.notify(f"Context: older messages summarized, about {now:,} tokens")
        return without_counts(result) if result != messages else messages
