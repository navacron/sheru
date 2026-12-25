"""What a tool is, and a helper for writing one."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, ValidationError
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


class FunctionTool[Args: BaseModel]:
    """A tool made from an async function and a Pydantic model of its arguments."""

    def __init__(
        self,
        name: str,
        description: str,
        args_model: type[Args],
        function: Callable[[Args, ToolContext], Awaitable[ToolOutput]],
        *,
        sequential: bool = True,
    ) -> None:
        schema = _drop_titles(args_model.model_json_schema())
        schema.pop("description", None)  # the class docstring is for programmers
        self.spec = ToolSpec(name=name, description=description, parameters=schema)
        self._args_model = args_model
        self._function = function
        self._sequential = sequential

    def validate(self, args: dict[str, Any]) -> str | None:
        try:
            self._args_model.model_validate(args)
        except ValidationError as error:
            problems = error.errors(include_url=False, include_input=False)
            return "; ".join(
                f"{'.'.join(str(part) for part in p['loc']) or 'arguments'}: {p['msg']}"
                for p in problems
            )
        return None

    def is_sequential(self, args: dict[str, Any]) -> bool:
        return self._sequential

    async def run(self, args: dict[str, Any], ctx: ToolContext) -> ToolOutput:
        return await self._function(self._args_model.model_validate(args), ctx)


class ToolRegistry:
    """The tools an agent has, in a fixed order."""

    def __init__(self, tools: list[Tool] | None = None) -> None:
        self._tools: dict[str, Tool] = {}
        for tool in tools or []:
            self.add(tool)

    def add(self, tool: Tool) -> None:
        if tool.spec.name in self._tools:
            raise ValueError(f"There is already a tool named {tool.spec.name!r}")
        self._tools[tool.spec.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return list(self._tools)

    def specs(self) -> list[ToolSpec]:
        return [tool.spec for tool in self._tools.values()]


def _drop_titles(schema: Any) -> Any:
    """Pydantic adds a title to everything. The model does not need them, and they cost tokens."""
    if isinstance(schema, list):
        return [_drop_titles(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    # A title is a string. A property that happens to be called "title" is a dict.
    return {
        key: _drop_titles(value)
        for key, value in schema.items()
        if not (key == "title" and isinstance(value, str))
    }
