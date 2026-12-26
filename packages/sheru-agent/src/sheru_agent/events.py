"""What the loop reports while it runs. Events inform; they cannot change behavior."""

from typing import Literal

from pydantic import BaseModel
from sheru_ai import Message, TextDelta, ThinkingDelta, ToolCall, Usage

from .tools import ToolOutput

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


class Notice(BaseModel):
    """Something a feature did that the user should know about, such as shortening the context."""

    type: Literal["notice"] = "notice"
    text: str


class HistoryReplaced(BaseModel):
    """A hook changed earlier messages, for example by compaction. `messages` is the new list."""

    type: Literal["history_replaced"] = "history_replaced"
    messages: list[Message]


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
    | Notice
    | HistoryReplaced
    | AgentEnd
)
