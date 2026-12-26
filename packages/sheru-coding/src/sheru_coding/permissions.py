"""Decide whether a tool call may run, and ask the user when it is not clearly safe.

This is a guardrail, not a sandbox: an approved command runs with all of the user's permissions.
"""

import asyncio
import shlex
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Literal

from pydantic import BaseModel
from sheru_agent import Hooks, Tool
from sheru_ai import ToolCall

Decision = Literal["allow", "ask"]

# Commands that only read. Each value lists options that would make it write or run something.
READ_ONLY: dict[str, set[str]] = {
    "ls": set(),
    "cat": set(),
    "head": set(),
    "tail": set(),
    "wc": set(),
    "pwd": set(),
    "echo": set(),
    "file": set(),
    "stat": set(),
    "which": set(),
    "du": set(),
    "cut": set(),
    "diff": set(),
    "grep": set(),
    "rg": {"--pre", "--pre-glob"},
    "find": {
        "-exec",
        "-execdir",
        "-ok",
        "-okdir",
        "-delete",
        "-fprint",
        "-fprint0",
        "-fprintf",
        "-fls",
    },
    "sort": {"-o", "--output"},
}
GIT_READ_ONLY = {"status", "log", "diff", "show", "blame", "ls-files", "rev-parse"}
GIT_UNSAFE = {"--output", "--ext-diff", "--textconv", "-c", "-C", "--exec-path", "--git-dir"}
SHELL_SPECIAL = set("<>`$;&(){}!\n")  # redirection, substitution, background jobs, subshells
PROTECTED = (".git", ".sheru")  # writing here can make code run later


class ApprovalRequest(BaseModel):
    tool_name: str
    summary: str  # for example, the full shell command
    reason: str  # why Sheru is asking
    remember_key: str | None = None  # None means "always" is not offered


class ApprovalReply(BaseModel):
    allow: bool
    remember_for_session: bool = False


Approver = Callable[[ApprovalRequest], Awaitable[ApprovalReply]]


def _inside(cwd: Path, path: str) -> bool:
    if path.startswith("~"):
        return False
    return (cwd / path).resolve().is_relative_to(cwd.resolve())


def check_path(cwd: Path, path: str, writing: bool) -> tuple[Decision, str]:
    if not _inside(cwd, path):
        return "ask", "it is outside the project folder"
    if writing:
        relative = (cwd / path).resolve().relative_to(cwd.resolve())
        if relative.parts and relative.parts[0] in PROTECTED:
            return "ask", f"files in {relative.parts[0]}/ can make code run later"
    return "allow", ""


def _part_is_read_only(cwd: Path, words: list[str]) -> bool:
    if not words:
        return False
    name, rest = words[0], words[1:]
    if name == "git":
        if not rest or rest[0] not in GIT_READ_ONLY:
            return False
        unsafe = GIT_UNSAFE
    elif name in READ_ONLY:
        unsafe = READ_ONLY[name]
    else:
        return False
    for word in rest:
        option, _, value = word.partition("=") if word.startswith("-") else ("", "", word)
        if option in unsafe:
            return False
        # Every other word might be a path, including a symlink. Patterns resolve inside anyway.
        if value and not _inside(cwd, value):
            return False
    return True


def check_command(cwd: Path, command: str) -> tuple[Decision, str]:
    """Allow only commands that clearly just read inside the project."""
    if any(ch in SHELL_SPECIAL for ch in command.replace("&&", "")):
        return "ask", "it uses shell features that could change files or run other commands"
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars="|&")
        lexer.whitespace_split = True
        words = list(lexer)
    except ValueError:
        return "ask", "it could not be parsed"
    parts: list[list[str]] = [[]]
    for word in words:
        if word in ("|", "&&"):
            parts.append([])
        elif set(word) <= set("|&"):
            return "ask", "it could not be parsed"
        else:
            parts[-1].append(word)
    if all(_part_is_read_only(cwd, part) for part in parts):
        return "allow", ""
    return "ask", "it is not on the read-only list"


def decide(cwd: Path, call: ToolCall, readable: tuple[Path, ...] = ()) -> tuple[Decision, str, str]:
    """Return the decision, why it was asked, and a one-line summary for the prompt.

    `readable` lists folders outside the project that `read` may use without asking, such as
    the folders of listed skills."""
    args = call.arguments
    match call.name:
        case "read":
            summary = f"read {args['path']}"
            target = (cwd / Path(args["path"]).expanduser()).resolve()
            if any(target.is_relative_to(folder.resolve()) for folder in readable):
                return "allow", "", summary
            return (*check_path(cwd, args["path"], writing=False), summary)
        case "write" | "edit":
            return (*check_path(cwd, args["path"], writing=True), f"{call.name} {args['path']}")
        case "bash":
            return (*check_command(cwd, args["command"]), args["command"])
        case "advisor":
            # It changes nothing. Sending the conversation is confirmed by the advisor itself.
            return "allow", "", "advisor"
    return "ask", "it is not a built-in tool", f"{call.name} {args}"


class Permissions(Hooks):
    """Allows what is clearly safe, asks about the rest, and denies when no one can answer."""

    def __init__(
        self,
        cwd: Path,
        approver: Approver | None,
        *,
        yolo: bool = False,
        readable: tuple[Path, ...] = (),
    ) -> None:
        self.cwd = cwd
        self.approver = approver
        self.yolo = yolo
        self.readable = readable
        self.always: set[str] = set()
        self._one_at_a_time = asyncio.Lock()

    async def before_tool(self, call: ToolCall, tool: Tool) -> str | None:
        if self.yolo:
            return None
        decision, reason, summary = decide(self.cwd, call, self.readable)
        key = f"{call.name}:{summary}"
        if decision == "allow" or key in self.always:
            return None
        if self.approver is None:
            return (
                f"Denied: {reason}. No one can approve actions in this run, so do not try it "
                "again in another form. Tell the user what to run instead."
            )
        async with self._one_at_a_time:
            if key in self.always:  # approved while this call waited
                return None
            answer = await self.approver(
                ApprovalRequest(
                    tool_name=call.name, summary=summary, reason=reason, remember_key=key
                )
            )
        if not answer.allow:
            return "The user denied this. Ask them how to proceed, or try something else."
        if answer.remember_for_session:
            self.always.add(key)
        return None
