"""The agent loop: ask the model, run the tools it wants, repeat until it stops asking."""

import asyncio
from collections.abc import Awaitable, Callable
from contextlib import aclosing
from dataclasses import dataclass, field
from pathlib import Path

from sheru_ai import (
    AssistantMessage,
    ContextOverflowError,
    ImageBlock,
    Message,
    MessageDone,
    ModelProfile,
    ModelRequest,
    Provider,
    ProviderError,
    ToolCall,
    ToolResultMessage,
    UserMessage,
    without_thinking,
)

from .events import (
    AgentEnd,
    AgentEvent,
    AgentStart,
    HistoryReplaced,
    MessageAdded,
    ModelDelta,
    ToolEnd,
    ToolStart,
    ToolUpdate,
    TurnEnd,
    TurnStart,
)
from .hooks import Hooks
from .tools import ToolContext, ToolOutput, ToolRegistry

Emit = Callable[[AgentEvent], Awaitable[None]]


# Every solved run recorded so far took at most 100 turns; failures went on to the old limit of
# 200, at about 4 million tokens each. Proposal 05 chose 120 from the recorded runs.
MAX_TURNS = 120


@dataclass
class AgentConfig:
    provider: Provider
    model: ModelProfile
    system: str
    tools: ToolRegistry
    cwd: Path
    hooks: list[Hooks] = field(default_factory=list)
    max_turns: int = MAX_TURNS
    max_cut_offs: int = 2  # replies in a row cut off before any tool call, before the run ends


CUT_OFF = (
    "Your reply was cut off at the output limit before you did anything. Do not plan "
    "everything at once: take the next step now, with a tool call, and think further as you go."
)


async def run_agent(
    config: AgentConfig,
    messages: list[Message],
    prompt: str,
    emit: Emit,
    images: list[ImageBlock] | None = None,
) -> AgentEnd:
    """Add `prompt`, with any attached images, to `messages`, and work until the model stops
    calling tools.

    `messages` is updated in place. It stays a valid conversation even if the run fails or is
    cancelled, so it can always be continued.
    """
    await emit(AgentStart())
    try:
        await _add(messages, [UserMessage(text=prompt, images=images or [])], emit)
        end = await _loop(config, messages, emit)
    except ProviderError as error:
        end = AgentEnd(reason="error", error=str(error))
    except asyncio.CancelledError:
        await emit(AgentEnd(reason="cancelled"))
        raise
    await emit(end)
    return end


async def _loop(config: AgentConfig, messages: list[Message], emit: Emit) -> AgentEnd:
    cut_offs = 0  # replies in a row that hit the output limit with no tool call
    for turn in range(1, config.max_turns + 1):
        await emit(TurnStart(turn=turn))
        for hook in config.hooks:
            await _replace(messages, await hook.before_request(list(messages)), emit)

        reply = await _ask_model(config, messages, emit)
        await _add(messages, [reply], emit)
        if reply.tool_calls:
            await _run_tools(config, reply, messages, emit)
        await emit(TurnEnd(turn=turn, usage=reply.usage))

        if reply.stop_reason == "refusal":
            return AgentEnd(reason="error", error="The model declined to continue")
        queued = [m for hook in config.hooks for m in await hook.queued_messages()]
        await _add(messages, queued, emit)
        if reply.tool_calls or queued:
            cut_offs = 0
            continue
        if reply.stop_reason != "length":
            return AgentEnd(reason="done")
        # Small models can spend the whole reply thinking. Ask for a step, a few times.
        cut_offs += 1
        if cut_offs > config.max_cut_offs:
            return AgentEnd(reason="length")
        await _add(messages, [UserMessage(text=CUT_OFF)], emit)
    return AgentEnd(reason="max_turns")


# --- Asking the model ---------------------------------------------------------------------


async def _ask_model(config: AgentConfig, messages: list[Message], emit: Emit) -> AssistantMessage:
    try:
        return await _stream_reply(config, messages, emit)
    except ContextOverflowError:
        for hook in config.hooks:
            shorter = await hook.on_overflow(list(messages))
            if shorter is not None:
                await _replace(messages, shorter, emit)
                return await _stream_reply(config, messages, emit)
        raise


async def _stream_reply(
    config: AgentConfig, messages: list[Message], emit: Emit
) -> AssistantMessage:
    request = ModelRequest(
        model=config.model,
        system=config.system,
        messages=messages,
        tools=config.tools.specs(),
    )
    async with aclosing(config.provider.stream(request)) as stream:
        async for event in stream:
            if isinstance(event, MessageDone):
                return event.message
            await emit(ModelDelta(delta=event))
    raise ProviderError("The provider's stream ended without a message")


# --- Running tools ------------------------------------------------------------------------


async def _run_tools(
    config: AgentConfig, reply: AssistantMessage, messages: list[Message], emit: Emit
) -> None:
    """Run every call in `reply` and add exactly one result for each, in order."""
    calls = reply.tool_calls
    outputs = [ToolOutput(text="Cancelled before it finished", is_error=True) for _ in calls]

    async def run(index: int) -> None:
        call = calls[index]
        await emit(ToolStart(call=call))
        output = await _run_call(config, call, reply, emit)
        await emit(ToolEnd(call_id=call.id, output=output))
        outputs[index] = output

    try:
        if any(_is_sequential(config, call) for call in calls):
            for index in range(len(calls)):
                await run(index)
        else:
            async with asyncio.TaskGroup() as group:
                for index in range(len(calls)):
                    group.create_task(run(index))
    finally:
        # Providers reject a conversation with an unanswered call, so this runs even on cancel.
        results = [
            ToolResultMessage(
                call_id=call.id,
                tool_name=call.name,
                text=output.text,
                is_error=output.is_error,
                images=output.images,
            )
            for call, output in zip(calls, outputs, strict=True)
        ]
        await _add(messages, results, emit)


async def _run_call(
    config: AgentConfig, call: ToolCall, reply: AssistantMessage, emit: Emit
) -> ToolOutput:
    async def on_update(text: str) -> None:
        await emit(ToolUpdate(call_id=call.id, text=text))

    try:
        problem = await _why_not(config, call, reply)
        if problem:
            output = ToolOutput(text=problem, is_error=True)
        else:
            tool = config.tools.get(call.name)
            assert tool is not None  # checked by _why_not
            context = ToolContext(cwd=config.cwd, call_id=call.id, on_update=on_update)
            output = await tool.run(call.arguments, context)
    except Exception as error:  # a broken tool is the model's problem to solve, not a crash
        output = ToolOutput(text=f"{type(error).__name__}: {error}", is_error=True)
    # Hooks see every result, errors included, so a log or a budget misses nothing.
    for hook in config.hooks:
        try:
            output = await hook.after_tool(call, output)
        except Exception as error:
            return ToolOutput(
                text=f"{type(error).__name__} in {type(hook).__name__}: {error}", is_error=True
            )
    return output


async def _why_not(config: AgentConfig, call: ToolCall, reply: AssistantMessage) -> str | None:
    """Return the reason a call must not run, or None if it may."""
    if reply.stop_reason != "tool_calls":
        return (
            "Not run: your reply was cut off, so the arguments may be incomplete. "
            "Send the call again, in smaller pieces if it is long."
        )
    tool = config.tools.get(call.name)
    if tool is None:
        return f"There is no tool named {call.name!r}. Available: {', '.join(config.tools.names())}"
    problem = call.parse_error or tool.validate(call.arguments)
    if problem:
        return f"Invalid arguments for {call.name}: {problem}"
    for hook in config.hooks:
        reason = await hook.before_tool(call, tool)
        if reason is not None:
            return reason or "Denied"
    return None


def _is_sequential(config: AgentConfig, call: ToolCall) -> bool:
    tool = config.tools.get(call.name)
    if tool is None or call.parse_error or tool.validate(call.arguments):
        return False  # it will not run
    return tool.is_sequential(call.arguments)


# --- Changing the conversation --------------------------------------------------------------


async def _add(messages: list[Message], new: list[Message], emit: Emit) -> None:
    messages.extend(new)
    for message in new:
        await emit(MessageAdded(message=message))


async def _replace(messages: list[Message], new: list[Message], emit: Emit) -> None:
    """Accept a hook's version of the conversation."""
    if new == messages:
        return
    if new[: len(messages)] == messages:  # only added to
        await _add(messages, new[len(messages) :], emit)
        return
    messages[:] = without_thinking(new)
    await emit(HistoryReplaced(messages=list(messages)))
