"""A checklist the model keeps for work with several steps (ablation 006).

Off by default. Pi leaves it out, because a list is more state for the model to keep right.
Claude Code, Codex and Manus keep one, so that the plan stays near the end of the context on
long tasks instead of scrolling out of the model's attention. One study (arXiv 2609.20804)
found that it nearly doubled a 30B model's success on SWE-Bench Verified, and changed little
for larger models. Sheru is for local models, so it is built behind a switch and measured.

The model sends the whole list each time, which leaves nothing to get out of step: there is no
add or remove, only "here is the plan now". After REMIND_AFTER other tool calls without an
update, the list is repeated at the end of the next tool result, so it is back in view. That
appends to the conversation and changes nothing earlier, so the prompt cache keeps working.
"""

from typing import Literal

from pydantic import BaseModel, Field
from sheru_agent import FunctionTool, Hooks, ToolContext, ToolOutput
from sheru_ai import AssistantMessage, Message, ToolCall, ToolResultMessage

MAX_ITEMS = 20
REMIND_AFTER = 6  # other tool calls before the plan is shown again

Status = Literal["pending", "in_progress", "done"]
MARKS = {"pending": "[ ]", "in_progress": "[>]", "done": "[x]"}


class Item(BaseModel):
    step: str = Field(min_length=1, max_length=300)
    status: Status = "pending"


DESCRIPTION = (
    "Keep a plan for work with several steps. Send the whole list each time, with at most one "
    "step in_progress. Skip it for simple tasks."
)
# Written out, without the $defs and $ref Pydantic would add, and without the length limits,
# which TodoArgs still checks: a third fewer tokens, and simpler for a small model to follow.
SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "step": {"type": "string"},
                    "status": {"type": "string", "enum": ["pending", "in_progress", "done"]},
                },
                "required": ["step", "status"],
            },
        }
    },
    "required": ["items"],
}


class TodoArgs(BaseModel):
    """Arguments of the `todo` tool."""

    items: list[Item] = Field(max_length=MAX_ITEMS)


def render(items: list[Item]) -> str:
    if not items:
        return "The plan is empty."
    done = sum(item.status == "done" for item in items)
    lines = [f"Plan, {done} of {len(items)} done:"]
    lines += [f"{MARKS[item.status]} {item.step}" for item in items]
    return "\n".join(lines)


class Todo(Hooks):
    """The current list, the `todo` tool that replaces it, and the reminder."""

    def __init__(self) -> None:
        self.items: list[Item] = []
        self.updates = 0
        self.reminders = 0
        self._since = 0  # other tool calls since the list was last sent or shown
        self._restored = False
        self.on = True  # off: no reminders, while the agent leaves the tool out

    def tool(self) -> FunctionTool[TodoArgs]:
        tool = FunctionTool("todo", DESCRIPTION, TodoArgs, self.run)
        tool.spec = tool.spec.model_copy(update={"parameters": SCHEMA})
        return tool

    async def run(self, args: TodoArgs, ctx: ToolContext) -> ToolOutput:
        active = [item for item in args.items if item.status == "in_progress"]
        if len(active) > 1:
            steps = ", ".join(repr(item.step[:40]) for item in active)
            return ToolOutput(
                text=f"Only one step can be in_progress at a time; you sent {steps}. "
                "Mark the others pending or done, and send the list again.",
                is_error=True,
            )
        self.items = list(args.items)
        self.updates += 1
        self._since = 0
        return ToolOutput(text=render(self.items), details={"todo": self.summary()})

    def summary(self) -> str:
        """For the chat's tool line: `2 of 5 done`."""
        done = sum(item.status == "done" for item in self.items)
        return f"{done} of {len(self.items)} done"

    @property
    def unfinished(self) -> bool:
        return any(item.status != "done" for item in self.items)

    def load(self, messages: list[Message]) -> None:
        """Take the plan from a conversation's last update, or none: after a resume, or after
        /tree moves to another branch, whose plan the old one must not leak into."""
        self.items = restore(messages)
        self._since = 0
        self._restored = True

    async def before_request(self, messages: list[Message]) -> list[Message]:
        """On the first request of a resumed session, take the plan from its last update."""
        if not self._restored:
            self.load(messages)
        return messages

    async def after_tool(self, call: ToolCall, output: ToolOutput) -> ToolOutput:
        if not self.on or call.name == "todo" or not self.unfinished:
            return output
        self._since += 1
        if self._since < REMIND_AFTER:
            return output
        self._since = 0
        self.reminders += 1
        reminder = f"\n\n[{render(self.items)}\nUpdate it with todo as steps finish.]"
        return output.model_copy(update={"text": output.text + reminder})


def restore(messages: list[Message]) -> list[Item]:
    """The list from the last successful `todo` call in the conversation, or none."""
    failed = {m.call_id for m in messages if isinstance(m, ToolResultMessage) and m.is_error}
    for message in reversed(messages):
        if not isinstance(message, AssistantMessage):
            continue
        for call in reversed(message.tool_calls):
            if call.name == "todo" and call.id not in failed:
                try:
                    return TodoArgs.model_validate(call.arguments).items
                except ValueError:
                    continue
    return []
