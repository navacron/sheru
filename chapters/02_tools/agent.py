"""Chapter 2: four tools.

WARNING: this runs commands and edits files without asking you. It starts in an empty temporary
folder, but nothing stops it from reaching the rest of your computer.

    uv run chapters/02_tools/agent.py
"""

import os
import subprocess
import tempfile
from pathlib import Path

from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

SYSTEM = "You are a coding agent. Use your tools to do what the user asks. Reply briefly when done."
MAX_LINES = 500


# --- Each tool is a class for its arguments and a function that does the work ---------------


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
    return f"{(done.stdout + done.stderr)[-10_000:]}\n(exit code {done.returncode})"


# --- The registry: adding a tool means adding one line --------------------------------------

REGISTRY = {
    "read": (Read, read),
    "write": (Write, write),
    "edit": (Edit, edit),
    "bash": (Bash, bash),
}


def describe(name: str, args_model: type[BaseModel]) -> dict:
    """Turn an argument class into the description the model sees."""
    schema = args_model.model_json_schema()
    description = schema.pop("description")
    schema.pop("title")
    for field in schema["properties"].values():
        field.pop("title")
    function = {"name": name, "description": description, "parameters": schema}
    return {"type": "function", "function": function}


TOOLS = [describe(name, args_model) for name, (args_model, _) in REGISTRY.items()]


def run_tool(name: str, arguments: str, cwd: Path) -> str:
    """Run one call. Every failure becomes text, so the model can read it and try again."""
    if name not in REGISTRY:
        return f"Error: no tool named {name}. Available: {', '.join(REGISTRY)}"
    args_model, function = REGISTRY[name]
    try:
        return function(args_model.model_validate_json(arguments), cwd)
    except ValidationError as error:
        problems = [f"{'.'.join(map(str, p['loc']))}: {p['msg']}" for p in error.errors()]
        return f"Error: invalid arguments: {'; '.join(problems)}"
    except Exception as error:
        return f"Error: {type(error).__name__}: {error}"


# --- The loop is the one from chapter 1 -----------------------------------------------------


def agent_loop(client: OpenAI, model: str, messages: list, cwd: Path) -> str:
    while True:
        response = client.chat.completions.create(model=model, messages=messages, tools=TOOLS)
        reply = response.choices[0].message
        messages.append(reply.model_dump(exclude_none=True))
        if not reply.tool_calls:
            return reply.content or ""
        for call in reply.tool_calls:
            print(f"[{call.function.name}] {call.function.arguments[:100]}")
            output = run_tool(call.function.name, call.function.arguments, cwd)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": output})


def main() -> None:
    client = OpenAI(
        base_url=os.environ.get("SHERU_BASE_URL", "http://localhost:11434/v1"),
        api_key=os.environ.get("SHERU_API_KEY", "not-needed"),
    )
    model = os.environ.get("SHERU_MODEL") or client.models.list().data[0].id
    cwd = Path(tempfile.mkdtemp(prefix="sheru-"))
    print(f"{model} working in {cwd}. Ctrl+D to quit.")

    messages: list = [{"role": "system", "content": SYSTEM}]
    while True:
        try:
            messages.append({"role": "user", "content": input("\nyou> ")})
        except (EOFError, KeyboardInterrupt):
            return
        print(agent_loop(client, model, messages, cwd))


if __name__ == "__main__":
    main()
