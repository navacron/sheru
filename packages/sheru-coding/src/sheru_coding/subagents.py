"""Subagents: the `task` tool hands part of the work to a fresh agent (spec 05).

A subagent is another call to `run_agent`, with an empty history. It sees only the task text,
works with its own tools and its own context window, and its final reply is the tool's result.
So a child can read thirty files and the parent receives one paragraph.

Two kinds:

- `explore` reads files and runs only read-only commands, in any permission mode. What would ask
  is denied instead, so it never interrupts the user. Several may run at once.
- `worker` has every core tool and asks through the parent's permissions, so it can never do
  more than the parent. One runs at a time, since workers share the working folder.

Children do not get the `task` tool: one level only.
"""

import asyncio
import json
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError
from sheru_agent import (
    AgentConfig,
    AgentEvent,
    Hooks,
    MessageAdded,
    Tool,
    ToolContext,
    ToolOutput,
    ToolRegistry,
    ToolStart,
    TurnEnd,
    run_agent,
)
from sheru_ai import AssistantMessage, ModelProfile, Provider, ToolCall, ToolSpec, Usage

from . import guard
from .advisor import add
from .context import CHARS_PER_TOKEN, ContextManager
from .output import OutputCap
from .permissions import Permissions, decide

Kind = Literal["explore", "worker"]
MAX_TURNS = 50
ANSWER_TOKENS = 2_000  # the most of a child's answer the parent sees
EXPLORE_TOOLS = ("read", "bash")

DESCRIPTION = """\
Hand a task to a fresh agent, which works on its own and returns only its final answer. \
It does not see this conversation: put everything it needs in `prompt`.
- explore: reads files and runs read-only commands. For finding things or answering a \
question about the code without filling this conversation with what it read. Several can run \
at once.
- worker: can also edit files and run commands. For a self-contained change."""

CHILD_SECTION = {
    "explore": """\
You are exploring this project for another agent, which gave you the task below. You can read \
files and run read-only commands such as `rg`, `ls` and `git log`; anything that changes \
something is refused. Your final reply is all that agent will see: answer the question fully, \
name the files, functions and line numbers that matter, and leave out what does not.""",
    "worker": """\
You are doing one task for another agent, which gave you the task below and cannot see your \
work. Do it, then reply with what you changed, how you checked it, and anything left undone.""",
}


class TaskArgs(BaseModel):
    """Arguments of the `task` tool."""

    agent: Kind = Field(description="explore (read only) or worker (can change files)")
    prompt: str = Field(description="The whole task, with any context the agent needs")


class ReadOnly(Hooks):
    """An explore child's permissions: read and read-only commands, and nothing that asks.

    Both lists apply, the strict one and the guarded one, so secrets stay unread too."""

    def __init__(self, cwd: Path, readable: tuple[Path, ...] = ()) -> None:
        self.cwd, self.readable = cwd, readable

    async def before_tool(self, call: ToolCall, tool: Tool) -> str | None:
        if call.name not in EXPLORE_TOOLS:
            return f"Denied: an explore task cannot use {call.name}."
        decision, reason, _ = decide(self.cwd, call, self.readable)
        if decision == "allow":
            decision, reason = guard.decide(self.cwd, call.name, call.arguments, self.readable)
        if decision == "allow":
            return None
        return (
            f"Denied: {reason}. An explore task can only read and run read-only commands. "
            "Find another way, or say in your answer what should be run."
        )


ChildEmit = Callable[[AgentEvent], Awaitable[None]]


class Subagents:
    """The `task` tool for one conversation, and what its children have used."""

    def __init__(
        self,
        provider: Provider,
        model: ModelProfile,
        cwd: Path,
        permissions: Permissions,
        tools: Callable[[], ToolRegistry],  # a fresh set of core tools for each child
        system: Callable[[str], str],  # the child's system prompt, from its own section
        *,
        summaries: bool = True,
        recorder: Callable[[Kind], ChildEmit] | None = None,  # saves a child's session
        max_turns: int = MAX_TURNS,
    ) -> None:
        self.provider, self.model, self.cwd = provider, model, cwd
        self.permissions = permissions
        self.tools, self.system = tools, system
        self.summaries = summaries
        self.recorder = recorder
        self.max_turns = max_turns
        self.tasks = 0
        self.usage = Usage(cost_usd=0.0)  # cost_usd becomes None once any cost is unknown
        self._parallel = asyncio.Semaphore(max(1, model.max_parallel_requests))
        self._one_worker = asyncio.Lock()

    def use(self, provider: Provider, model: ModelProfile) -> None:
        """/model: children use the new model too."""
        self.provider, self.model = provider, model
        self._parallel = asyncio.Semaphore(max(1, model.max_parallel_requests))

    def tool(self) -> "TaskTool":
        return TaskTool(self)

    async def run(self, args: TaskArgs, ctx: ToolContext) -> ToolOutput:
        self.tasks += 1
        explore = args.agent == "explore"
        tools = self.tools()
        if explore:
            tools = ToolRegistry([t for n in EXPLORE_TOOLS if (t := tools.get(n)) is not None])
        system = self.system(CHILD_SECTION[args.agent])
        specs = json.dumps([t.model_dump() for t in tools.specs()])
        fixed = len(system + specs) // CHARS_PER_TOKEN
        rules: Hooks = (
            ReadOnly(self.cwd, self.permissions.readable) if explore else self.permissions
        )
        context = ContextManager(self.provider, self.model, fixed, summaries=self.summaries)
        config = AgentConfig(
            provider=self.provider,
            model=self.model,
            system=system,
            tools=tools,
            cwd=self.cwd,
            hooks=[rules, OutputCap(), context],
            max_turns=self.max_turns,
        )
        used = Usage(cost_usd=0.0)
        last = ""
        steps = 0
        record = self.recorder(args.agent) if self.recorder else None

        async def emit(event: AgentEvent) -> None:
            nonlocal used, last, steps
            if record is not None:
                await record(event)
            match event:
                case TurnEnd(usage=usage):
                    if usage.cost_usd is None:  # most servers report no cost: price it
                        usage = usage.model_copy(update={"cost_usd": self.model.cost(usage)})
                    used = add(used, usage)
                case MessageAdded(message=AssistantMessage() as reply) if reply.text.strip():
                    last = reply.text.strip()
                case ToolStart(call=call):
                    steps += 1
                    await ctx.on_update(f"{args.agent}: {_describe(call)}\n")

        gate = self._parallel if explore else self._one_worker
        try:
            async with gate:
                end = await run_agent(config, [], args.prompt, emit)
        finally:  # a cancelled child's tokens were still spent
            self.usage = add(self.usage, used)
        details: dict[str, Any] = {"subagent": args.agent, "steps": steps}
        details["usage"] = used.model_dump()
        if end.reason == "max_turns":
            text = f"The {args.agent} task stopped after {self.max_turns} turns, unfinished."
            return ToolOutput(text=_with(text, last), is_error=True, details=details)
        if end.reason != "done":
            text = f"The {args.agent} task stopped: {end.error or end.reason}."
            return ToolOutput(text=_with(text, last), is_error=True, details=details)
        if not last:
            return ToolOutput(text="The task gave no answer.", is_error=True, details=details)
        return ToolOutput(text=_capped(last), details=details)


class TaskTool:
    """`task`. It is a class rather than a FunctionTool because whether a call may run
    alongside others depends on its arguments: explore may, worker may not."""

    def __init__(self, owner: Subagents) -> None:
        self.owner = owner
        schema = TaskArgs.model_json_schema()
        schema.pop("title", None)
        schema.pop("description", None)
        for field in schema.get("properties", {}).values():
            field.pop("title", None)
        self.spec = ToolSpec(name="task", description=DESCRIPTION, parameters=schema)

    def validate(self, args: dict[str, Any]) -> str | None:
        try:
            TaskArgs.model_validate(args)
        except ValidationError as error:
            problems = error.errors(include_url=False, include_input=False)
            return "; ".join(f"{'.'.join(map(str, p['loc']))}: {p['msg']}" for p in problems)
        return None

    def is_sequential(self, args: dict[str, Any]) -> bool:
        return args.get("agent") != "explore"

    async def run(self, args: dict[str, Any], ctx: ToolContext) -> ToolOutput:
        return await self.owner.run(TaskArgs.model_validate(args), ctx)


def _describe(call: ToolCall) -> str:
    if call.name == "bash":
        return f"$ {call.arguments.get('command', '')}"[:100]
    return f"{call.name} {call.arguments.get('path', '')}"[:100]


def _capped(text: str) -> str:
    limit = ANSWER_TOKENS * CHARS_PER_TOKEN
    if len(text) <= limit:
        return text
    return text[:limit] + "\n[the rest of the answer was cut off]"


def _with(text: str, last: str) -> str:
    return f"{text} Its last words:\n{_capped(last)}" if last else text
