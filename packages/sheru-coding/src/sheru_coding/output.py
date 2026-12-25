"""Keep tool output small enough to send. This is the M2 cap; context management comes in M4."""

from typing import Literal

from sheru_agent import Hooks, ToolOutput
from sheru_ai import ToolCall

MAX_LINES = 2_000
MAX_BYTES = 50_000


def cap(text: str, keep: Literal["head", "tail"]) -> tuple[str, bool]:
    """Cut `text` to the limits, keeping its start or end. Also say whether it was cut."""
    lines = text.splitlines(keepends=True)
    if len(lines) <= MAX_LINES and len(text.encode()) <= MAX_BYTES:
        return text, False
    lines = lines[:MAX_LINES] if keep == "head" else lines[-MAX_LINES:]
    kept: list[str] = []
    size = 0
    for line in lines if keep == "head" else reversed(lines):
        size += len(line.encode())
        if size > MAX_BYTES:
            break
        kept.append(line)
    if keep == "tail":
        kept.reverse()
    return "".join(kept), True


class OutputCap(Hooks):
    """A safety net for tools that do not cap their own output. Keeps the start."""

    async def after_tool(self, call: ToolCall, output: ToolOutput) -> ToolOutput:
        text, cut = cap(output.text, "head")
        if not cut:
            return output
        note = (
            f"\n[Output cut to {len(text.splitlines())} lines of {len(output.text.splitlines())}]"
        )
        return output.model_copy(update={"text": text + note})
