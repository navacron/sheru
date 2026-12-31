"""The advisor: a second, more capable model, offered to the working model as a tool (spec 10).

The working model decides when to call it. A call sends the conversation so far, as the plain
transcript that compaction uses, to the advisor model with no tools, so it can advise but not act.
Its answer, capped, is the tool's result. Anthropic's server-side advisor tool does the same
between Claude models; this one runs in the client, so any two models can be paired.
"""

from collections.abc import Awaitable, Callable
from contextlib import aclosing
from dataclasses import dataclass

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

ADVISOR_SYSTEM = """\
You advise a coding agent that is working on a task for a user. You see its conversation so \
far: the task, each tool it called and what came back. You cannot run tools yourself.

Give the agent what it most needs next: a short plan, the likely cause of a problem, a check it \
has skipped, or a warning that its approach will not work. Be concrete: name files, commands and \
functions. If it is on the right track, say so in one line. Keep it under 300 words."""

PROMPT_SECTION = """\
You have an `advisor` tool: a stronger model that sees this whole conversation. Call it after \
a first look around, before substantive work on a task of more than a few steps; when you are \
stuck; and before declaring a hard task done. It cannot act, only advise. You may call it \
{max_calls} times per user message."""

TASK_CHARS = 4_000  # the start of the conversation, with the task, is always kept


class AdvisorArgs(BaseModel):
    """Arguments of the `advisor` tool."""

    question: str = Field(
        "",
        description="What you want advice on. Optional: the advisor sees the whole conversation.",
    )


Confirm = Callable[[], Awaitable[bool]]


@dataclass
class AdvisorChoice:
    """The advisor the user configured: which model, and its limits."""

    provider: Provider
    model: ModelProfile
    max_calls: int = 3  # per user message
    max_output_tokens: int = 1_500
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
        max_calls: int = 3,
        max_output_tokens: int = 1_500,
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
            "Ask a stronger model for advice. It sees this whole conversation.",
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
        reply_room = min(self.max_output_tokens, budget.reserve)
        fixed = len(ADVISOR_SYSTEM) // CHARS_PER_TOKEN + 200  # the system prompt and headings
        room = max(self.model.context_window - reply_room - fixed, 2_000)
        text = fit(transcript(self.history()), room * CHARS_PER_TOKEN)
        question = args.question.strip() or "What should the agent do next?"
        prompt = f"# Conversation\n\n{text}\n\n# The agent asks\n\n{question}"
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
                        return self._answer(event.message)
        except ProviderError as error:
            return ToolOutput(text=f"The advisor could not be reached: {error}", is_error=True)
        return ToolOutput(text="The advisor gave no answer.", is_error=True)

    def _answer(self, reply: AssistantMessage) -> ToolOutput:
        usage = reply.usage
        if usage.cost_usd is None:  # most servers report no cost: price it from the profile
            usage = usage.model_copy(update={"cost_usd": self.model.cost(usage)})
        self.usage = add(self.usage, usage)
        # details reach the screen and the --json events, never the model.
        details = {"advisor_model": self.model.id, "usage": usage.model_dump()}
        if not reply.text.strip():
            return ToolOutput(text="The advisor gave no answer.", is_error=True, details=details)
        cut = " [cut off at the length limit]" if reply.stop_reason == "length" else ""
        return ToolOutput(text=reply.text.strip() + cut, details=details)
