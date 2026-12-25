"""Places where a feature can change what the loop does."""

from sheru_ai import Message, ToolCall

from .tools import Tool, ToolOutput


class Hooks:
    """Does nothing. Subclass it and override what you need."""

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
        """Return messages the user typed while the agent was working."""
        return []
