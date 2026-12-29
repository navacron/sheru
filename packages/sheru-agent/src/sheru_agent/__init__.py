"""The agent loop, and the tools, hooks and events that attach to it."""

from .events import (
    AgentEnd,
    AgentEvent,
    AgentStart,
    EndReason,
    HistoryReplaced,
    MessageAdded,
    ModelDelta,
    Notice,
    ToolEnd,
    ToolStart,
    ToolUpdate,
    TurnEnd,
    TurnStart,
)
from .hooks import Hooks
from .loop import MAX_TURNS, AgentConfig, Emit, run_agent
from .tools import FunctionTool, Tool, ToolContext, ToolOutput, ToolRegistry

__all__ = [
    "AgentConfig",
    "MAX_TURNS",
    "AgentEnd",
    "AgentEvent",
    "AgentStart",
    "Emit",
    "HistoryReplaced",
    "EndReason",
    "FunctionTool",
    "Hooks",
    "MessageAdded",
    "ModelDelta",
    "Notice",
    "Tool",
    "ToolContext",
    "ToolEnd",
    "ToolOutput",
    "ToolRegistry",
    "ToolStart",
    "ToolUpdate",
    "TurnEnd",
    "TurnStart",
    "run_agent",
]
