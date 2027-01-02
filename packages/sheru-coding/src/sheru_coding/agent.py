"""The coding agent: the loop, with the coding tools, permissions and prompt attached."""

import json
from collections.abc import Callable
from pathlib import Path

from sheru_agent import (
    MAX_TURNS,
    AgentConfig,
    AgentEnd,
    Emit,
    HistoryReplaced,
    Hooks,
    Notice,
    ToolRegistry,
    run_agent,
)
from sheru_ai import (
    AssistantMessage,
    ImageBlock,
    Message,
    ModelProfile,
    Provider,
    ToolResultMessage,
    UserMessage,
    without_thinking,
)

from .advisor import Advisor, AdvisorChoice
from .context import CHARS_PER_TOKEN, ContextManager, estimate, size
from .files import FileState, file_tools
from .mcp import DirectTool, Mcp
from .output import OutputCap
from .permissions import Approver, Mode, Permissions
from .prompt import project_instructions, system_prompt
from .shell import shell_tool
from .skills import PROJECT_SKILLS, find_skills, notes_section, skills_section, user_skills
from .subagents import ChildEmit, Kind, Subagents
from .todo import Todo


def core_tools(
    *, images: bool = False, keep_background: bool = False, files: FileState | None = None
) -> ToolRegistry:
    """`files` is what the model has read, so `write` and `edit` notice changes made since.
    An agent passes its own, so rebuilding the tools does not forget it."""
    return ToolRegistry(
        [
            *file_tools(files or FileState(), images=images),
            shell_tool(keep_background=keep_background),
        ]
    )


class CodingAgent:
    """One conversation in one project folder. The caller saves it (see sessions.py)."""

    def __init__(
        self,
        provider: Provider,
        model: ModelProfile,
        cwd: Path,
        approver: Approver | None,  # None: anything that would ask is denied
        emit: Emit,
        *,
        yolo: bool = False,
        permissions: Mode = "guarded",  # what asks first: see permissions.py and guard.py
        max_turns: int = MAX_TURNS,
        system: str | None = None,
        keep_background: bool = False,  # ablation 002: background jobs outlive their command
        summaries: bool = True,  # compaction's last step; off leaves only caps and elision
        skills: bool = True,
        trusted: bool = False,  # the user trusts this folder's own skills
        notes: bool = False,  # off until evals show a benefit (spec 04)
        advisor: AdvisorChoice | None = None,  # a second model, offered as a tool (spec 10)
        subagents: bool = False,  # the `task` tool (spec 05); off until ablations decide
        record_child: Callable[[Kind], ChildEmit] | None = None,  # saves each child's session
        mcp: Mcp | None = None,  # MCP servers, through one `mcp` tool (spec 05)
        mcp_on: bool = True,  # False: keep the servers for use_mcp(True), but add nothing yet
        todo: bool = False,  # a checklist tool for long work (ablation 006); off by default
    ) -> None:
        cwd = cwd.resolve()
        self.messages: list[Message] = []
        # Kept for the whole session: tools are rebuilt on /model, /mcp, /todo, /subagents and
        # /advisor, and a fresh record would let `write` overwrite changes it never saw.
        self.files = FileState()
        self.advisor: Advisor | None = None
        if advisor is not None:
            self.advisor = Advisor(
                advisor.provider,
                advisor.model,
                lambda: self.messages,
                max_calls=advisor.max_calls,
                max_output_tokens=advisor.max_output_tokens,
                confirm=advisor.confirm,
                paid=advisor.paid,
            )
            self.advisor.turned_off = lambda: self.use_advisor(False)
        self.skills = []
        if skills:
            self.skills = find_skills(user_skills()) + (
                find_skills(cwd / PROJECT_SKILLS) if trusted else []
            )
        readable = tuple({skill.path.parent for skill in self.skills})
        self.permissions = Permissions(
            cwd, approver, yolo=yolo, mode=permissions, readable=readable
        )
        self.mcp = mcp if mcp is not None and mcp.servers else None
        self.mcp_on = mcp_on and self.mcp is not None
        self.direct: list[DirectTool] = []  # tools of `direct` servers, after connect_mcp()
        if self.mcp is not None:
            self.permissions.always.update(self.mcp.allowed())  # `allow` in the user's file
        # The parts of the system prompt, by name, for /context.
        self.prompt_parts: dict[str, str] = {}
        self._instructions: list | None = None  # None: the caller gave the whole prompt
        if system is None:
            self._instructions = project_instructions(cwd)
            base = system_prompt(cwd, instructions=[])
            self.prompt_parts = {
                "System prompt": base,
                "Project instructions": system_prompt(cwd, self._instructions)[len(base) :],
                "Skills list": skills_section(self.skills) or "",
                "Notes": notes_section(cwd) if notes else "",
                "MCP servers": self._mcp_section(),
                "Advisor": self._advisor_section(),
            }
            system = self._system(cwd)
        else:
            self.prompt_parts = {"System prompt": system}
        self.keep_background = keep_background
        self.todo = Todo()  # kept while off, so /todo off and on keeps the plan
        self.todo.on = todo
        # The task tool. Kept once made, so its usage survives /subagents off and on.
        self.subagents: Subagents | None = None
        self.subagents_on = subagents
        self._child_system = system_prompt(cwd, instructions=None) if system is None else system
        self._record_child, self._summaries = record_child, summaries
        if subagents:
            self.subagents = self._make_subagents(provider, model, cwd)
        tools = self._tools(model)
        self.context = ContextManager(
            provider,
            model,
            self._fixed(system, tools),
            summaries=summaries,
            notify=lambda text: emit(Notice(text=text)),
        )
        # Order matters: permissions first, then the safety cap, then the context budget.
        hooks: list[Hooks] = [self.permissions, OutputCap(), self.todo, self.context]
        self.config = AgentConfig(
            provider=provider,
            model=model,
            system=system,
            tools=tools,
            cwd=cwd,
            hooks=hooks,
            max_turns=max_turns,
        )
        self._emit = emit

    def _make_subagents(self, provider: Provider, model: ModelProfile, cwd: Path) -> Subagents:
        base = self._child_system
        return Subagents(
            provider,
            model,
            cwd,
            self.permissions,
            # Read when each child starts, so a child of a switched model gets its tools.
            lambda: core_tools(
                images=self.subagents.model.image_input if self.subagents else False,
                keep_background=self.keep_background,
            ),
            lambda section: f"{base}\n\n{section}",
            summaries=self._summaries,
            recorder=self._record_child,
        )

    def _advisor_section(self) -> str:
        on = self.advisor is not None and self.advisor.enabled
        return self.advisor.prompt_section if on and self.advisor is not None else ""

    def use_advisor(self, on: bool) -> None:
        """/advisor off and on: take the advisor tool and its prompt lines away, or give them
        back, so a model is never offered a tool it may not use. Both change, so the next
        request starts a new prompt cache, as with /mcp."""
        if self.advisor is None:
            return
        self.advisor.enabled = on
        if on and self.advisor.allowed is False:
            self.advisor.allowed = None  # refused earlier: ask again at the next call
        if self._instructions is not None:
            self.prompt_parts["Advisor"] = self._advisor_section()
            self.config.system = self._system(self.config.cwd)
        self._rebuild_tools()

    def _mcp_section(self) -> str:
        return self.mcp.prompt_section if self.mcp is not None and self.mcp_on else ""

    def _system(self, cwd: Path) -> str:
        names = ("Skills list", "Notes", "MCP servers", "Advisor")
        extra = [self.prompt_parts[k] for k in names if self.prompt_parts[k]]
        return system_prompt(cwd, self._instructions, extra=extra)

    def use_mcp(self, on: bool) -> None:
        """/mcp on and off: add or remove the `mcp` tool and the servers' prompt lines. Both
        change, so the next request starts a new prompt cache. Off does not stop servers that
        already started; the session's end does."""
        self.mcp_on = on and self.mcp is not None
        if self._instructions is not None:
            self.prompt_parts["MCP servers"] = self._mcp_section()
            self.config.system = self._system(self.config.cwd)
        self._rebuild_tools()

    async def connect_mcp(self) -> list[str]:
        """Connect the `direct` MCP servers and declare their tools. Returns what failed.
        Call it before the first message, so the tool list does not change later."""
        if self.mcp is None or not self.mcp_on:
            return []
        self.direct, problems = await self.mcp.direct_tools()
        self.permissions.direct_keys = {
            t.spec.name: f"mcp:{t.server}/{t.tool.name}" for t in self.direct
        }
        if self.direct:
            self._rebuild_tools()
        return problems

    async def close(self) -> None:
        """Stop the MCP servers this conversation started."""
        if self.mcp is not None:
            await self.mcp.close()

    def _rebuild_tools(self) -> None:
        tools = self._tools(self.config.model)
        self.config.tools = tools
        fixed = self._fixed(self.config.system, tools)
        self.context.use(self.config.provider, self.config.model, fixed)

    def use_todo(self, on: bool) -> None:
        """/todo on and off: add or remove the `todo` tool. The tool list changes, so the next
        request starts a new prompt cache."""
        self.todo.on = on
        self._rebuild_tools()

    def use_subagents(self, on: bool) -> None:
        """/subagents on and off: add or remove the task tool. The tool list changes, so the
        next request starts a new prompt cache, as after /model."""
        if on and self.subagents is None:
            self.subagents = self._make_subagents(
                self.config.provider, self.config.model, self.config.cwd
            )
        self.subagents_on = on
        self._rebuild_tools()

    def _tools(self, model: ModelProfile) -> ToolRegistry:
        """The core tools, then the advisor if there is one: the core prefix stays the same."""
        tools = core_tools(
            images=model.image_input, keep_background=self.keep_background, files=self.files
        )
        if self.subagents is not None and self.subagents_on:
            tools.add(self.subagents.tool())
        if self.todo.on:
            tools.add(self.todo.tool())
        if self.mcp is not None and self.mcp_on:
            tools.add(self.mcp.tool())
            for tool in self.direct:
                tools.add(tool)
        if self.advisor is not None and self.advisor.enabled:
            tools.add(self.advisor.tool())
        return tools

    @staticmethod
    def _fixed(system: str, tools: ToolRegistry) -> int:
        """Tokens sent with every request, estimated: the system prompt and tool definitions."""
        return len(system + json.dumps([t.model_dump() for t in tools.specs()])) // CHARS_PER_TOKEN

    async def prompt(self, text: str, images: list[ImageBlock] | None = None) -> AgentEnd:
        if self.advisor is not None:
            self.advisor.new_message()
        return await run_agent(self.config, self.messages, text, self._emit, images)

    async def compact(self, focus: str = "") -> bool:
        """Summarize the conversation now. False if there was too little to summarize, or the
        summary failed (the messages are then kept)."""
        shorter = await self.context.compact(self.messages, focus)
        if shorter == self.messages:
            return False
        self.messages[:] = without_thinking(shorter)
        await self._emit(HistoryReplaced(messages=list(self.messages)))
        return True

    def switch_model(self, provider: Provider, model: ModelProfile) -> None:
        """Continue the same conversation with another model. Its prompt cache starts empty.

        The tools are rebuilt, because `read` returns images only to a model that sees them."""
        tools = self._tools(model)
        if self.subagents is not None:
            self.subagents.use(provider, model)
        self.config.provider, self.config.model, self.config.tools = provider, model, tools
        self.context.use(provider, model, self._fixed(self.config.system, tools))

    def context_parts(self) -> list[tuple[str, int]]:
        """What fills the context window, in estimated tokens, for /context."""
        parts = [(name, len(text) // CHARS_PER_TOKEN) for name, text in self.prompt_parts.items()]
        specs = json.dumps([t.model_dump() for t in self.config.tools.specs()])
        parts.append(("Tool definitions", len(specs) // CHARS_PER_TOKEN))
        groups = {"Your messages": 0, "Model replies and tool calls": 0, "Tool results": 0}
        for message in self.messages:
            if isinstance(message, UserMessage):
                groups["Your messages"] += size(message)
            elif isinstance(message, AssistantMessage):
                groups["Model replies and tool calls"] += size(message)
            elif isinstance(message, ToolResultMessage):
                groups["Tool results"] += size(message)
        return [(name, tokens) for name, tokens in [*parts, *groups.items()] if tokens]

    def context_used(self) -> int:
        return estimate(self.messages, self.context.fixed)
