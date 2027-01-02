"""The advisor: a second, more capable model, offered to the working model as a tool (spec 10).

The working model decides when to call it and what to send: all of the conversation, its recent
part or none, as the plain transcript that compaction uses, and any files it names, as they are
on disk now. Nothing else is added, so the same tool serves a plan, a code review and a final
check. The advisor model gets no tools, so it can advise but not act. Its answer, as long as the
working model asked for, is the tool's result. Anthropic's server-side advisor tool does the same
between Claude models; this one runs in the client, so any two models can be paired.
"""

from collections.abc import Awaitable, Callable
from contextlib import aclosing
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field
from sheru_agent import FunctionTool, ToolContext, ToolOutput
from sheru_ai import (
    AssistantMessage,
    Message,
    MessageDone,
    ModelProfile,
    ModelRequest,
    Provider,
    ProviderError,
    Usage,
    UserMessage,
)

from .context import CHARS_PER_TOKEN, Budget, transcript
from .guard import inside, is_secret

ADVISOR_SYSTEM = """\
You advise a coding agent that is working on a task for a user. You see its conversation so \
far: the task, each tool it called and what came back. You cannot run tools yourself.

You see only what the agent chose to send: some or all of its conversation, the files it named \
as they are now, and its question. If something you need is missing, say what to send next time.

Give the agent what it most needs next: a plan, the likely cause of a problem, bugs and weak spots \
in its code ranked by importance, requirements it has not met, or a warning that its approach will \
not work. Be concrete: name files, commands and functions. If it is on the right track, say so."""

LENGTHS = {
    "short": (2_000, "Answer in under 300 words."),
    "long": (None, "Be thorough, up to about 1,500 words: this is a plan or a review."),
}

PROMPT_SECTION = """\
You have an `advisor` tool: a stronger model that advises but cannot act. It sees only what you \
send: the conversation (`history`) and the `files` you list. Call it to plan before writing code, \
sending the task's brief; to review code once it runs, sending those files; when stuck; and \
before finishing, to check the work against the requirements. Ask for `reply: long` for a plan \
or a review. You may call it {max_calls} times per user message."""

TASK_CHARS = 4_000  # the start of the conversation, with the task, is always kept
PART_CHARS = 16_000  # of any one message: more than the summarizer sees, less than a whole log
RECENT_CHARS = 24_000  # history "recent": the task, then the newest part
FILE_CHARS = 60_000  # of any one file


class AdvisorArgs(BaseModel):
    """Arguments of the `advisor` tool."""

    question: str = Field("", description="What you want advice on.")
    files: list[str] = Field(
        default_factory=list,
        description="Files to send, as they are now.",
    )
    history: Literal["all", "recent", "none"] = Field(
        "all", description="How much of this conversation to send."
    )
    reply: Literal["short", "long"] = Field("short", description="long for a plan or a review.")


Confirm = Callable[[], Awaitable[bool]]


@dataclass
class AdvisorChoice:
    """The advisor the user configured: which model, and its limits."""

    provider: Provider
    model: ModelProfile
    max_calls: int = 6  # per user message
    max_output_tokens: int = 6_000  # a long reply; a short one is at most 2,000
    confirm: Confirm | None = None  # asked once, before the first call
    paid: bool = True  # False for a free local server: its cost is shown as "local"


def fit(text: str, limit: int) -> str:
    """The transcript cut to `limit` characters: the start, with the task, and the newest part."""
    if len(text) <= limit:
        return text
    head = text[: min(TASK_CHARS, limit // 4)]
    tail = text[-(limit - len(head)) :]
    return f"{head}\n\n[... {len(text) - len(head) - len(tail)} characters left out ...]\n\n{tail}"


def add(total: Usage, usage: Usage) -> Usage:
    unknown = total.cost_usd is None or usage.cost_usd is None
    cost = None if unknown else (total.cost_usd or 0) + (usage.cost_usd or 0)
    return Usage(
        input_tokens=total.input_tokens + usage.input_tokens,
        cache_read_tokens=total.cache_read_tokens + usage.cache_read_tokens,
        cache_write_tokens=total.cache_write_tokens + usage.cache_write_tokens,
        output_tokens=total.output_tokens + usage.output_tokens,
        cost_usd=cost,
    )


class Advisor:
    """One advisor for one conversation. `history` returns the conversation as it is now."""

    def __init__(
        self,
        provider: Provider,
        model: ModelProfile,
        history: Callable[[], list[Message]],
        *,
        max_calls: int = 6,
        max_output_tokens: int = 6_000,
        confirm: Confirm | None = None,  # asked before the first call; None: no need to ask
        paid: bool = True,
    ) -> None:
        self.paid = paid
        self.provider, self.model, self.history = provider, model, history
        self.max_calls, self.max_output_tokens = max_calls, max_output_tokens
        self.confirm = confirm
        self.allowed: bool | None = None if confirm else True  # the user's answer, once asked
        # /advisor off and on. Off takes the tool and prompt lines away (CodingAgent.use_advisor)
        self.enabled = True
        self.turned_off: Callable[[], None] = lambda: None  # the agent removes the tool
        self.calls_this_message = 0
        self.calls = 0
        self.usage = Usage(cost_usd=0.0)  # cost_usd becomes None once any call's cost is unknown

    @property
    def prompt_section(self) -> str:
        return PROMPT_SECTION.format(max_calls=self.max_calls)

    def new_message(self) -> None:
        """The user sent a message: the call limit starts again."""
        self.calls_this_message = 0

    def tool(self) -> FunctionTool[AdvisorArgs]:
        return FunctionTool(
            "advisor",
            "Ask a stronger model for advice. It sees only what you send.",
            AdvisorArgs,
            self.ask,
            sequential=False,  # it changes nothing
        )

    async def ask(self, args: AdvisorArgs, ctx: ToolContext) -> ToolOutput:
        if not self.enabled:
            return ToolOutput(
                text="The user has turned the advisor off for now. Continue without it.",
                is_error=True,
            )
        if self.allowed is None and self.confirm is not None:
            self.allowed = await self.confirm()
            if not self.allowed:  # refused: the model is not offered it again this session
                self.turned_off()
        if not self.allowed:
            return ToolOutput(
                text="The user did not allow the conversation to be sent to the advisor. "
                "Continue without it, and do not call it again.",
                is_error=True,
            )
        if self.calls_this_message >= self.max_calls:
            return ToolOutput(
                text=f"The advisor was already asked {self.max_calls} times for this message. "
                "Continue on your own.",
                is_error=True,
            )
        self.calls_this_message += 1
        self.calls += 1
        budget = Budget(self.model.context_window, self.model.max_output_tokens)
        most, length = LENGTHS[args.reply]
        reply_room = min(most or self.max_output_tokens, self.max_output_tokens, budget.reserve)
        fixed = len(ADVISOR_SYSTEM) // CHARS_PER_TOKEN + 200  # the system prompt and headings
        room = max(self.model.context_window - reply_room - fixed, 2_000) * CHARS_PER_TOKEN
        files, left_out = attach(ctx.cwd, args.files, room * 2 // 3)
        room -= len(files)
        if args.history == "none":
            history = "The agent sent none of its conversation."
        else:
            whole = transcript(self.history(), PART_CHARS)
            history = fit(whole, min(room, RECENT_CHARS) if args.history == "recent" else room)
        question = args.question.strip() or "What should the agent do next?"
        prompt = f"# Conversation\n\n{history}\n\n"
        if files:
            prompt += f"# Files, as they are now\n\n{files}\n\n"
        prompt += f"# The agent asks\n\n{question}\n\n{length}"
        request = ModelRequest(
            model=self.model,
            system=ADVISOR_SYSTEM,
            messages=[UserMessage(text=prompt)],
            max_output_tokens=reply_room,
        )
        try:
            async with aclosing(self.provider.stream(request)) as stream:
                async for event in stream:
                    if isinstance(event, MessageDone):
                        return self._answer(event.message, left_out)
        except ProviderError as error:
            return ToolOutput(text=f"The advisor could not be reached: {error}", is_error=True)
        return ToolOutput(text="The advisor gave no answer.", is_error=True)

    def _answer(self, reply: AssistantMessage, left_out: list[str] | None = None) -> ToolOutput:
        usage = reply.usage
        if usage.cost_usd is None:  # most servers report no cost: price it from the profile
            usage = usage.model_copy(update={"cost_usd": self.model.cost(usage)})
        self.usage = add(self.usage, usage)
        # details reach the screen and the --json events, never the model.
        details = {"advisor_model": self.model.id, "usage": usage.model_dump()}
        if not reply.text.strip():
            return ToolOutput(text="The advisor gave no answer.", is_error=True, details=details)
        cut = " [cut off at the length limit]" if reply.stop_reason == "length" else ""
        note = f"\n\n[Not sent: {'; '.join(left_out)}]" if left_out else ""
        return ToolOutput(text=reply.text.strip() + cut + note, details=details)


def attach(cwd: Path, paths: list[str], room: int) -> tuple[str, list[str]]:
    """The files the working model named, as they are now, in `room` characters, and the
    ones left out, with why. Only files in the project, and none that may hold secrets: the
    same files `read` opens without asking."""
    parts: list[str] = []
    left_out: list[str] = []
    used = 0
    for path in dict.fromkeys(p.strip() for p in paths if p.strip()):
        if not inside(cwd, path) or is_secret(cwd, path):
            left_out.append(f"{path} (outside the project, or may hold secrets)")
            continue
        if used >= room:
            left_out.append(f"{path} (no room left)")
            continue
        try:
            text = read_ends(cwd / path, FILE_CHARS)
        except (OSError, ValueError):
            left_out.append(f"{path} (not a readable file)")
            continue
        part = f"## {path}\n```\n{text}\n```"
        if used + len(part) > room:
            left_out.append(f"{path} (no room left)")
            continue
        parts.append(part)
        used += len(part)
    return "\n\n".join(parts), left_out


def read_ends(path: Path, limit: int) -> str:
    """A file's text in at most `limit` characters: all of it, or its start and its end. Only
    those ends are read, so a large log costs no more than a small one."""
    if not path.is_file():
        raise ValueError("not a file")
    end = limit * 2  # bytes kept from each end: enough for `limit` characters of most text
    with path.open("rb") as file:
        size = file.seek(0, 2)
        file.seek(0)
        if size <= end * 2:
            return fit(file.read().decode(errors="replace"), limit)
        head = file.read(end).decode(errors="replace")
        file.seek(size - end)
        tail = file.read().decode(errors="replace")
    half = limit // 2
    return f"{head[:half]}\n\n[... about {size - 2 * end:,} bytes left out ...]\n\n{tail[-half:]}"
