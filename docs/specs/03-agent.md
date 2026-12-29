# 03. sheru-agent

The loop, and the two ways to attach things to it: tools and hooks. **`loop.py` must stay under 300 lines**, checked by a test.

## Tools

```python
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel
from sheru_ai import ImageBlock, ToolSpec


class ToolOutput(BaseModel):
    text: str
    is_error: bool = False
    images: list[ImageBlock] = []  # copied into the ToolResultMessage
    details: dict[str, Any] = {}  # for the UI; never sent to the model


@dataclass
class ToolContext:
    cwd: Path
    call_id: str
    on_update: Callable[[str], Awaitable[None]]  # live output for the UI


class Tool(Protocol):
    spec: ToolSpec

    def validate(self, args: dict[str, Any]) -> str | None:
        """Return what is wrong with the arguments, or None."""
        ...

    def is_sequential(self, args: dict[str, Any]) -> bool:
        """True if this call can change anything. Called only with valid arguments."""
        ...

    async def run(self, args: dict[str, Any], ctx: ToolContext) -> ToolOutput: ...


class ToolRegistry:
    """The tools an agent has, in a fixed order. Do not add any while it runs."""

    def add(self, tool: Tool) -> None: ...

    def get(self, name: str) -> Tool | None: ...

    def specs(self) -> list[ToolSpec]: ...
```

Most tools use `FunctionTool`, which combines an async function with a Pydantic model of its arguments. It builds the JSON Schema, leaves out parts the model does not need, and validates arguments.

## Events

Events are how the UI, the session store and evals see what happens. They only inform; they cannot change behavior.

```python
from typing import Literal

from pydantic import BaseModel
from sheru_agent import ToolOutput
from sheru_ai import Message, TextDelta, ThinkingDelta, ToolCall, Usage

EndReason = Literal["done", "length", "max_turns", "error", "cancelled"]


class AgentStart(BaseModel):
    type: Literal["agent_start"] = "agent_start"


class TurnStart(BaseModel):
    type: Literal["turn_start"] = "turn_start"
    turn: int


class ModelDelta(BaseModel):
    type: Literal["model_delta"] = "model_delta"
    delta: TextDelta | ThinkingDelta


class MessageAdded(BaseModel):
    type: Literal["message_added"] = "message_added"
    message: Message


class ToolStart(BaseModel):
    type: Literal["tool_start"] = "tool_start"
    call: ToolCall


class ToolUpdate(BaseModel):
    type: Literal["tool_update"] = "tool_update"
    call_id: str
    text: str


class ToolEnd(BaseModel):
    type: Literal["tool_end"] = "tool_end"
    call_id: str
    output: ToolOutput


class TurnEnd(BaseModel):
    type: Literal["turn_end"] = "turn_end"
    turn: int
    usage: Usage


class AgentEnd(BaseModel):
    type: Literal["agent_end"] = "agent_end"
    reason: EndReason
    error: str | None = None


AgentEvent = (
    AgentStart
    | TurnStart
    | ModelDelta
    | MessageAdded
    | ToolStart
    | ToolUpdate
    | ToolEnd
    | TurnEnd
    | AgentEnd
)
```

## Hooks

Hooks can change behavior. The base class does nothing, so a hook overrides only what it needs.

```python
from sheru_agent import Tool, ToolOutput
from sheru_ai import Message, ToolCall


class Hooks:
    async def before_request(self, messages: list[Message]) -> list[Message]:
        """Return the messages to use from now on. Used for compaction."""
        return messages

    async def on_overflow(self, messages: list[Message]) -> list[Message] | None:
        """The provider said the context is too long. Return a shorter list, or None."""
        return None

    async def before_tool(self, call: ToolCall, tool: Tool) -> str | None:
        """Return None to allow, or a reason to deny. Used for permissions."""
        return None

    async def after_tool(self, call: ToolCall, output: ToolOutput) -> ToolOutput:
        """Return the output the model will see. Used for output caps."""
        return output

    async def queued_messages(self) -> list[Message]:
        """Messages the user typed while the agent was working."""
        return []
```

An agent takes a list of hooks, run in order. For `before_tool`, the first denial wins. If a hook raises an exception in `before_tool`, the call is denied.

## The loop

```python
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path

from sheru_agent import AgentEnd, AgentEvent, Hooks, ToolRegistry
from sheru_ai import Message, ModelProfile, Provider


@dataclass
class AgentConfig:
    provider: Provider
    model: ModelProfile
    system: str
    tools: ToolRegistry
    cwd: Path
    hooks: list[Hooks] = field(default_factory=list)
    max_turns: int = 120  # MAX_TURNS: proposal 05 chose it from the recorded runs


async def run_agent(
    config: AgentConfig,
    messages: list[Message],
    prompt: str,
    emit: Callable[[AgentEvent], Awaitable[None]],
    images: list[ImageBlock] | None = None,  # attached to the prompt
) -> AgentEnd:
    """Add `prompt` to `messages` and work until the model stops calling tools."""
    ...
```

`messages` is updated in place. It stays a valid conversation even when a run fails or is cancelled, so the caller can always continue it.

In outline:

```python
async def loop_outline(messages, model, tools, hooks):
    while True:
        messages = await hooks.before_request(messages)
        reply = await model.stream(messages, tools)
        messages.append(reply)
        if not reply.tool_calls:
            queued = await hooks.queued_messages()
            if not queued:
                return messages
            messages.extend(queued)
            continue
        messages.extend(await run_tools(reply.tool_calls, tools, hooks))
        messages.extend(await hooks.queued_messages())
```

## Rules

1. **Every tool call gets exactly one result**, in the order the calls were made. Vendors reject transcripts that break this.
2. **Order of execution.** If `is_sequential` is true for any call in a batch, the whole batch runs in order. Otherwise calls run in parallel.
3. **Before a tool runs:** find the tool, check `parse_error`, validate arguments, then ask `before_tool`. Any failure becomes an error result. After it, every result, including a refusal or an exception the tool raised, passes through `after_tool`. A hook that raises turns the result into an error naming the hook.
4. **Cut-off and refused replies.** If `stop_reason` is `length`, no tool call in that message runs. Each gets an error asking the model to send it again, shorter. If there were no calls, the loop adds a user message asking for the next step as a tool call and goes on: small models can spend a whole reply thinking. After `max_cut_offs` (2) such replies in a row, the run ends with reason `length`, not `done`. A `refusal` ends the run with reason `error`.
5. **Overflow.** On `ContextOverflowError`, call `on_overflow` and retry once. A second overflow ends the run with reason `error`.
6. **Cancellation** uses normal asyncio cancellation. Tools clean up child processes. Unanswered calls get a "cancelled" result so the session can continue.
7. **Turn limit.** At `max_turns` the run ends with that reason. It is never reported as success. The default, 120, is above every solved run recorded (at most 100 turns) and well below where failures went on to under the old limit of 200 ([proposal 05](../proposals/05-stop-sooner-and-chat-tools.md)). In a chat, typing "continue" starts a new run on the same conversation.
8. **Provider errors** end the run with `AgentEnd(reason="error")`. Messages so far are kept.
9. **Edited history loses its thinking blocks.** If a hook returns anything other than the same messages with new ones added, the loop removes all thinking blocks, because providers may reject them (see [02](02-ai.md#providers)).

## Acceptance tests

All use `FakeProvider`.

- No tools, one tool, several tools, and parallel calls that finish out of order.
- Each rule above has at least one test, including cancellation during a shell command.
- An unknown tool, invalid arguments and a crashing tool each return an error result, and the loop continues.
- A transcript checker confirms rule 1 after every test.
- `loop.py` is under 300 lines and imports nothing from `sheru_coding` or any vendor SDK.
