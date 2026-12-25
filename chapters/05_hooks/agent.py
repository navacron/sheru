"""Chapter 5: hooks and permissions.

Works in the folder you start it from. It asks before anything that is not clearly safe, but
that is a guardrail, not a sandbox: an approved command can do anything you can.

    uv run chapters/05_hooks/agent.py
"""

import os
import shlex
import subprocess
from collections.abc import Callable
from pathlib import Path

from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

SYSTEM = "You are a coding agent. Use your tools to do what the user asks. Reply briefly when done."
MAX_LINES = 500


# --- The four tools from chapter 2, unchanged ------------------------------------------------


class Read(BaseModel):
    """Read a text file. Long files are cut; use offset to continue."""

    path: str
    offset: int = Field(1, ge=1, description="First line to return")


def read(args: Read, cwd: Path) -> str:
    lines = (cwd / args.path).read_text().splitlines()
    end = args.offset - 1 + MAX_LINES
    text = "\n".join(lines[args.offset - 1 : end])
    if end < len(lines):
        text += f"\n[{len(lines) - end} more lines. Continue with offset={end + 1}]"
    return text


class Write(BaseModel):
    """Create or replace a file."""

    path: str
    content: str


def write(args: Write, cwd: Path) -> str:
    path = cwd / args.path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(args.content)
    return f"Wrote {args.path}"


class Edit(BaseModel):
    """Replace text in a file. `old` must match exactly one place."""

    path: str
    old: str = Field(min_length=1)
    new: str


def edit(args: Edit, cwd: Path) -> str:
    path = cwd / args.path
    text = path.read_text()
    count = text.count(args.old)
    if count != 1:
        raise ValueError(f"`old` matches {count} places in {args.path}. It must match exactly one")
    path.write_text(text.replace(args.old, args.new))
    return f"Edited {args.path}"


class Bash(BaseModel):
    """Run a shell command. Use it to search, list files and run tests."""

    command: str


def bash(args: Bash, cwd: Path) -> str:
    done = subprocess.run(
        args.command, shell=True, cwd=cwd, capture_output=True, text=True, timeout=120
    )
    return f"{done.stdout + done.stderr}\n(exit code {done.returncode})"


REGISTRY = {
    "read": (Read, read),
    "write": (Write, write),
    "edit": (Edit, edit),
    "bash": (Bash, bash),
}


def describe(name: str, args_model: type[BaseModel]) -> dict:
    schema = args_model.model_json_schema()
    description = schema.pop("description")
    schema.pop("title")
    for field in schema["properties"].values():
        field.pop("title")
    function = {"name": name, "description": description, "parameters": schema}
    return {"type": "function", "function": function}


TOOLS = [describe(name, args_model) for name, (args_model, _) in REGISTRY.items()]


# --- New: hooks are the places where a feature can change what the loop does ------------------


class Hooks:
    """Does nothing. A feature overrides only the methods it needs."""

    def before_tool(self, name: str, args: BaseModel) -> str | None:
        """Return None to let the call run, or a reason to refuse it."""
        return None

    def after_tool(self, name: str, args: BaseModel, output: str) -> str:
        """Return the output the model will see."""
        return output


# --- Hook 1: permissions ----------------------------------------------------------------------

READ_ONLY = {"ls", "cat", "head", "tail", "wc", "grep", "rg", "pwd", "echo"}
SHELL_SPECIAL = set("<>|;&$`(){}\n")  # redirection, pipes, substitution, background jobs


def inside(cwd: Path, path: str) -> bool:
    """True if `path` stays inside `cwd`, after following `..` and symlinks."""
    return not path.startswith("~") and (cwd / path).resolve().is_relative_to(cwd.resolve())


def needs_asking(cwd: Path, name: str, args: BaseModel) -> str | None:
    """Return why this call needs the user's approval, or None if it is clearly safe."""
    if isinstance(args, Read | Write | Edit):
        return None if inside(cwd, args.path) else "it is outside the project folder"
    assert isinstance(args, Bash)
    if any(ch in SHELL_SPECIAL for ch in args.command):
        return "it uses shell features that could change files or run other commands"
    try:
        words = shlex.split(args.command)
    except ValueError:
        return "it could not be parsed"
    if not words or words[0] not in READ_ONLY:
        return "it is not on the read-only list"
    if not all(inside(cwd, word) for word in words[1:] if not word.startswith("-")):
        return "it names something outside the project folder"
    return None


class Permissions(Hooks):
    def __init__(self, cwd: Path, ask: Callable[[str], str] = input) -> None:
        self.cwd = cwd
        self.ask = ask  # tests pass a function instead of the keyboard

    def before_tool(self, name: str, args: BaseModel) -> str | None:
        reason = needs_asking(self.cwd, name, args)
        if reason is None:
            return None
        try:
            answer = self.ask(f"Allow {name} {args.model_dump()}? It asks because {reason}. [y/N] ")
        except EOFError:  # no one to answer, so the answer is no
            answer = ""
        return None if answer.strip().lower() in ("y", "yes") else "The user said no"


# --- Hook 2: keep long output from filling the context -----------------------------------------


class OutputCap(Hooks):
    def __init__(self, max_chars: int = 10_000) -> None:
        self.max_chars = max_chars

    def after_tool(self, name: str, args: BaseModel, output: str) -> str:
        if len(output) <= self.max_chars:
            return output
        # For commands the end matters most: that is where errors and exit codes are.
        return f"[First {len(output) - self.max_chars} characters cut]\n{output[-self.max_chars :]}"


# --- The loop asks the hooks, but never knows what they are for --------------------------------


def run_tool(name: str, arguments: str, cwd: Path, hooks: list[Hooks]) -> str:
    if name not in REGISTRY:
        return f"Error: no tool named {name}. Available: {', '.join(REGISTRY)}"
    args_model, function = REGISTRY[name]
    try:
        args = args_model.model_validate_json(arguments)
    except ValidationError as error:
        problems = [f"{'.'.join(map(str, p['loc']))}: {p['msg']}" for p in error.errors()]
        return f"Error: invalid arguments: {'; '.join(problems)}"
    for hook in hooks:
        refusal = hook.before_tool(name, args)
        if refusal is not None:
            return f"Error: not run. {refusal}"  # the first refusal wins
    try:
        output = function(args, cwd)
    except Exception as error:
        output = f"Error: {type(error).__name__}: {error}"
    for hook in hooks:
        output = hook.after_tool(name, args, output)
    return output


def agent_loop(client: OpenAI, model: str, messages: list, cwd: Path, hooks: list[Hooks]) -> str:
    while True:
        response = client.chat.completions.create(model=model, messages=messages, tools=TOOLS)
        reply = response.choices[0].message
        messages.append(reply.model_dump(exclude_none=True))
        if not reply.tool_calls:
            return reply.content or ""
        for call in reply.tool_calls:
            print(f"[{call.function.name}] {call.function.arguments[:100]}")
            output = run_tool(call.function.name, call.function.arguments, cwd, hooks)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": output})


def main() -> None:
    client = OpenAI(
        base_url=os.environ.get("SHERU_BASE_URL", "http://localhost:11434/v1"),
        api_key=os.environ.get("SHERU_API_KEY", "not-needed"),
    )
    model = os.environ.get("SHERU_MODEL") or client.models.list().data[0].id
    cwd = Path.cwd()
    hooks = [Permissions(cwd), OutputCap()]
    print(f"{model} working in {cwd}. It asks before anything risky. Ctrl+D to quit.")

    messages: list = [{"role": "system", "content": SYSTEM}]
    while True:
        try:
            messages.append({"role": "user", "content": input("\nyou> ")})
        except (EOFError, KeyboardInterrupt):
            return
        print(agent_loop(client, model, messages, cwd, hooks))


if __name__ == "__main__":
    main()
