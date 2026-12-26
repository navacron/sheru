"""The coding agent: the loop, with the coding tools, permissions and prompt attached."""

import json
from pathlib import Path

from sheru_agent import AgentConfig, AgentEnd, Emit, Hooks, Notice, ToolRegistry, run_agent
from sheru_ai import ImageBlock, Message, ModelProfile, Provider

from .context import CHARS_PER_TOKEN, ContextManager
from .files import FileState, file_tools
from .output import OutputCap
from .permissions import Approver, Permissions
from .prompt import system_prompt
from .shell import shell_tool


def core_tools(*, images: bool = False, keep_background: bool = False) -> ToolRegistry:
    return ToolRegistry(
        [*file_tools(FileState(), images=images), shell_tool(keep_background=keep_background)]
    )


class CodingAgent:
    """One conversation in one project folder.

    Sessions and compaction arrive in M4. Until then a full context ends the run with an error.
    """

    def __init__(
        self,
        provider: Provider,
        model: ModelProfile,
        cwd: Path,
        approver: Approver | None,  # None: anything that would ask is denied
        emit: Emit,
        *,
        yolo: bool = False,
        max_turns: int = 200,
        system: str | None = None,
        keep_background: bool = False,  # ablation 002: background jobs outlive their command
        summaries: bool = True,  # compaction's last step; off leaves only caps and elision
    ) -> None:
        cwd = cwd.resolve()
        self.permissions = Permissions(cwd, approver, yolo=yolo)
        system = system if system is not None else system_prompt(cwd)
        tools = core_tools(images=model.image_input, keep_background=keep_background)
        fixed = len(system + json.dumps([t.model_dump() for t in tools.specs()]))
        self.context = ContextManager(
            provider,
            model,
            fixed // CHARS_PER_TOKEN,
            summaries=summaries,
            notify=lambda text: emit(Notice(text=text)),
        )
        # Order matters: permissions first, then the safety cap, then the context budget.
        hooks: list[Hooks] = [self.permissions, OutputCap(), self.context]
        self.config = AgentConfig(
            provider=provider,
            model=model,
            system=system,
            tools=tools,
            cwd=cwd,
            hooks=hooks,
            max_turns=max_turns,
        )
        self.messages: list[Message] = []
        self._emit = emit

    async def prompt(self, text: str, images: list[ImageBlock] | None = None) -> AgentEnd:
        return await run_agent(self.config, self.messages, text, self._emit, images)
