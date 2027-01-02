"""Decide whether a tool call may run, and ask the user when it is not clearly safe.

This file holds the strict mode, `ask`, which allows only what clearly just reads, and the hook
that applies a mode. The default mode, `guarded`, is in guard.py: it allows ordinary work and
asks only before what is hard to undo.

This is a guardrail, not a sandbox: an approved command runs with all of the user's permissions.
"""

import asyncio
import re
import shlex
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Literal

from pydantic import BaseModel
from sheru_agent import Hooks, Tool
from sheru_ai import ToolCall

from sheru_coding import guard

Decision = Literal["allow", "ask"]
# guarded (the default): ask only before what is hard to undo (guard.py). ask: allow only what
# clearly just reads. yolo: allow everything.
Mode = Literal["guarded", "ask", "yolo"]
MODES: tuple[Mode, ...] = ("guarded", "ask", "yolo")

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
# Redirections that only merge or discard output. They are taken out before checking.
HARMLESS = re.compile(r"(?<![^\s])(?:2>&1|[12&]?>\s*/dev/null)(?=\s|$|\|)")

# "Always" covers a program, not one exact command line: these name what runs in their first
# two words (git add, npm test), these run the program named after them (uv run pytest), and
# these run anything they are given, so they are only ever remembered as an exact command.
SUBCOMMANDS = {"git", "uv", "npm", "pnpm", "yarn", "bun", "cargo", "go", "pip", "pip3", "poetry"}
RUNNERS = {("uv", "run"), ("npx",), ("pnpm", "exec"), ("poetry", "run"), ("bunx",)}
NEVER_WIDEN = {
    "sudo", "su", "doas", "bash", "sh", "zsh", "env", "xargs", "eval", "exec", "command",
    "nohup", "time", "timeout", "nice", "curl", "wget", "ssh", "scp", "rsync",
}  # fmt: skip


class ApprovalRequest(BaseModel):
    tool_name: str
    summary: str  # for example, the full shell command
    reason: str  # why Sheru is asking
    remember_key: str | None = None  # None means "always" is not offered
    remember_label: str = ""  # what "always" would cover, such as `python -m pytest`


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


def split_command(command: str) -> list[list[str]] | str:
    """The words of each part of a command joined by | or &&, or why it cannot be split."""
    command = HARMLESS.sub("", command)
    if any(ch in SHELL_SPECIAL for ch in command.replace("&&", "")):
        return "it uses shell features that could change files or run other commands"
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars="|&")
        lexer.whitespace_split = True
        words = list(lexer)
    except ValueError:
        return "it could not be parsed"
    parts: list[list[str]] = [[]]
    for word in words:
        if word in ("|", "&&"):
            parts.append([])
        elif set(word) <= set("|&"):
            return "it could not be parsed"
        else:
            parts[-1].append(word)
    return parts


def check_command(cwd: Path, command: str) -> tuple[Decision, str]:
    """Allow only commands that clearly just read inside the project."""
    parts = split_command(command)
    if isinstance(parts, str):
        return "ask", parts
    if all(_part_is_read_only(cwd, part) for part in parts):
        return "allow", ""
    return "ask", "it is not on the read-only list"


def program(words: list[str]) -> list[str] | None:
    """The words that name what a command part runs, such as ["python", "-m", "pytest"], or
    None when it should only be remembered as an exact command."""
    if not words or "=" in words[0] or words[0] in NEVER_WIDEN:
        return None
    for runner in RUNNERS:
        if tuple(words[: len(runner)]) == runner:
            rest = program(words[len(runner) :])
            return None if rest is None else [*runner, *rest]
    name = words[0]
    if name in ("python", "python3") or name.startswith("python3."):
        if len(words) >= 3 and words[1] == "-m":
            return words[:3]
        if len(words) >= 2 and not words[1].startswith("-"):
            return words[:2]  # a script: python run.py
        return None  # python -c runs anything
    if name in SUBCOMMANDS:
        return words[:2] if len(words) >= 2 and not words[1].startswith("-") else None
    return [name]


def remember_keys(cwd: Path, command: str, mode: Mode = "ask") -> list[str] | None:
    """What "always" remembers for a command: the program of each part that asked, if every
    such part names one and its other arguments stay inside the project. None: remember only
    the exact command."""
    if mode == "guarded":
        return guarded_keys(cwd, command)
    else:
        split = split_command(command)
        if isinstance(split, str):
            return None
        parts = [part for part in split if not _part_is_read_only(cwd, part)]
    keys = []
    for part in parts:
        name = program(part)
        if name is None or not _arguments_inside(cwd, part[len(name) :]):
            return None
        keys.append("bash:" + " ".join(name))
    return keys


# Programs whose paths say what they change: outside the project, "always" covers the exact part.
MOVES_FILES = guard.DESTRUCTIVE | {"mv", "cp", "ln", "tee", "install", "git", "tar", "unzip"}


def guarded_keys(cwd: Path, command: str) -> list[str] | None:
    """What "always" remembers in guarded mode, where only risky parts ask: a program with any
    arguments, such as `npx vite`, so the next run with other flags or paths does not ask again.
    Narrower for what could do harm anywhere: a part that deletes or moves files outside the
    project, runs a shell or `sudo`, or can run anything, is remembered exactly, though inside
    any command; a
    redirection that writes outside the project, or reads a file that may hold secrets, is
    remembered for that one file."""
    parts = guard.asked_parts(cwd, command)
    if parts is None:
        return None
    keys: list[str] = []
    for words, asks, targets in parts:
        if asks:
            name = program(words)
            wide = name is not None and not (
                name[0] in MOVES_FILES and not _arguments_inside(cwd, words[len(name) :])
            )
            keys.append("bash:" + " ".join(name) if wide and name else "bash=" + shlex.join(words))
        keys.extend("bash" + target for target in targets)  # bash>file or bash<file
    return keys


def describe(key: str) -> str:
    """How the approval prompt names what "always" covers."""
    what = key[len("bash:") :]  # each kind starts with five characters: bash: bash= bash> bash<
    if key.startswith("bash:"):
        return f"`{what}` with any arguments"
    if key.startswith("bash="):
        return f"`{what}` exactly"
    return f"reading {what}" if key.startswith("bash<") else f"writing {what}"


def _arguments_inside(cwd: Path, words: list[str]) -> bool:
    """Every word might be a path, including a symlink; text that is not one resolves inside."""
    for word in words:
        value = word.partition("=")[2] if word.startswith("-") else word
        if value and not _inside(cwd, value):
            return False
    return True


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
        case "task":
            # Each step of the child is checked by its own rules (subagents.py).
            return "allow", "", f"task {args.get('agent', '')}"
        case "mcp":
            return guard.mcp_decision(args)
        case "todo":  # it only keeps the model's own list
            return "allow", "", f"todo: {len(args.get('items') or [])} steps"
    return "ask", "it is not a built-in tool", f"{call.name} {args}"


class Permissions(Hooks):
    """Allows what the mode says is safe, asks about the rest, and denies when no one can
    answer. "Always" answers are remembered for the session."""

    def __init__(
        self,
        cwd: Path,
        approver: Approver | None,
        *,
        yolo: bool = False,
        mode: Mode = "guarded",
        readable: tuple[Path, ...] = (),
    ) -> None:
        self.cwd = cwd
        self.approver = approver
        self.mode: Mode = "yolo" if yolo else mode
        self.readable = readable
        self.always: set[str] = set()
        # A direct MCP tool's name, `server__tool`, can be read two ways, so its permission is
        # keyed by the server and tool it really is: name -> "mcp:server/tool".
        self.direct_keys: dict[str, str] = {}
        self._one_at_a_time = asyncio.Lock()

    async def before_tool(self, call: ToolCall, tool: Tool) -> str | None:
        if self.mode == "yolo":
            return None
        decision, reason, summary = decide(self.cwd, call, self.readable)
        if self.mode == "guarded":
            decision, reason = guard.decide(self.cwd, call.name, call.arguments, self.readable)
        keys, label = self.remembered(call, summary)
        if decision == "allow" or all(k in self.always for k in keys):
            return None
        if self.approver is None:
            return (
                f"Denied: {reason}. No one can approve actions in this run, so do not try it "
                "again in another form. Tell the user what to run instead."
            )
        async with self._one_at_a_time:
            if all(k in self.always for k in keys):  # approved while this call waited
                return None
            answer = await self.approver(
                ApprovalRequest(
                    tool_name=call.name,
                    summary=summary,
                    reason=reason,
                    remember_key=" ".join(keys),
                    remember_label=label,
                )
            )
        if not answer.allow:
            return "The user denied this. Ask them how to proceed, or try something else."
        if answer.remember_for_session:
            self.always.update(keys)
        return None

    def remembered(self, call: ToolCall, summary: str) -> tuple[list[str], str]:
        """The keys "always" adds for this call, and how to describe them."""
        if call.name == "bash":
            keys = remember_keys(self.cwd, call.arguments["command"], self.mode)
            if keys and self.mode == "guarded":
                return keys, ", ".join(describe(k) for k in keys)
            if keys:
                names = ", ".join(f"`{k.removeprefix('bash:')}`" for k in keys)
                return keys, f"{names} in this project"
        elif call.name == "mcp":
            where = f"{call.arguments.get('server')}/{call.arguments.get('tool')}"
            return [f"mcp:{where}"], f"every call of {where}"
        elif call.name not in ("read", "write", "edit"):
            if call.name in self.direct_keys:  # a direct MCP tool
                key = self.direct_keys[call.name]
                return [key], f"every call of {key.removeprefix('mcp:')}"
            return [f"tool:{call.name}"], f"every {call.name} call"
        return [f"{call.name}:{summary}"], "this exact action"
