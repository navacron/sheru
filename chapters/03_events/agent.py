"""Chapter 3: streaming and events.

WARNING: this runs shell commands written by a model, without asking you. It starts in an empty
temporary folder, but nothing stops a command from reaching the rest of your computer.

    uv run chapters/03_events/agent.py
"""

import json
import os
import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from openai import OpenAI
from rich.console import Console

SYSTEM = "You are a coding agent. Use bash to do what the user asks. Reply briefly when done."
BASH = {
    "type": "function",
    "function": {
        "name": "bash",
        "description": "Run a shell command and return its output.",
        "parameters": {
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"],
        },
    },
}


# --- Everything the loop can report ---------------------------------------------------------


@dataclass
class Text:
    """A piece of the answer, as soon as it arrives."""

    text: str


@dataclass
class ToolStarted:
    command: str


@dataclass
class ToolFinished:
    output: str
    seconds: float


@dataclass
class Finished:
    turns: int


Event = Text | ToolStarted | ToolFinished | Finished
Emit = Callable[[Event], None]


# --- The loop reports what happens. It never prints. ----------------------------------------


def agent_loop(client: OpenAI, model: str, messages: list, cwd: Path, emit: Emit) -> None:
    turns = 0
    while True:
        turns += 1
        reply = stream_reply(client, model, messages, emit)
        messages.append(reply)
        if "tool_calls" not in reply:
            emit(Finished(turns))
            return
        for call in reply["tool_calls"]:
            output = run_bash(call["function"]["arguments"], cwd, emit)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": output})


def stream_reply(client: OpenAI, model: str, messages: list, emit: Emit) -> dict:
    """Emit text as it arrives, and return the complete message at the end."""
    text = ""
    calls: dict[int, dict] = {}
    finished = False
    stream = client.chat.completions.create(
        model=model, messages=messages, tools=[BASH], stream=True
    )
    for chunk in stream:
        if not chunk.choices:
            continue
        finished = finished or chunk.choices[0].finish_reason is not None
        delta = chunk.choices[0].delta
        if delta.content:
            text += delta.content
            emit(Text(delta.content))
        for part in delta.tool_calls or []:
            # A call arrives in pieces: its id and name first, then its arguments bit by bit.
            empty = {"id": part.id, "type": "function", "function": {"name": "", "arguments": ""}}
            call = calls.setdefault(part.index, empty)
            call["function"]["name"] += part.function.name or ""
            call["function"]["arguments"] += part.function.arguments or ""
    if not finished:
        raise ConnectionError("The reply was cut off")

    reply: dict = {"role": "assistant", "content": text}
    if calls:
        reply["tool_calls"] = list(calls.values())
    return reply


def run_bash(arguments: str, cwd: Path, emit: Emit) -> str:
    try:
        command = json.loads(arguments)["command"]
    except (ValueError, KeyError, TypeError) as error:
        return f"Error: invalid arguments: {error}"
    emit(ToolStarted(command))
    started = time.monotonic()
    try:
        done = subprocess.run(
            command, shell=True, cwd=cwd, capture_output=True, text=True, timeout=120
        )
        output = f"{(done.stdout + done.stderr)[-10_000:]}\n(exit code {done.returncode})"
    except subprocess.TimeoutExpired:
        output = "Error: the command took longer than 120 seconds"
    emit(ToolFinished(output, time.monotonic() - started))
    return output


# --- One listener: the terminal -------------------------------------------------------------


def make_printer(console: Console) -> Emit:
    def show(event: Event) -> None:
        # markup=False: model and command output is text, not Rich formatting.
        match event:
            case Text(text):
                console.print(text, end="", markup=False, highlight=False)
            case ToolStarted(command):
                console.print(f"\n$ {command}", style="cyan", markup=False, highlight=False)
            case ToolFinished(output, seconds):
                preview = "\n".join(output.strip().splitlines()[-5:])
                console.print(preview, style="dim", markup=False, highlight=False)
                console.print(f"{seconds:.1f}s", style="dim")
            case Finished(turns):
                console.print(f"\n({turns} model calls)", style="dim")

    return show


def main() -> None:
    client = OpenAI(
        base_url=os.environ.get("SHERU_BASE_URL", "http://localhost:11434/v1"),
        api_key=os.environ.get("SHERU_API_KEY", "not-needed"),
    )
    model = os.environ.get("SHERU_MODEL") or client.models.list().data[0].id
    cwd = Path(tempfile.mkdtemp(prefix="sheru-"))
    console = Console()
    console.print(f"{model} working in {cwd}. Ctrl+D to quit.", markup=False)

    messages: list = [{"role": "system", "content": SYSTEM}]
    while True:
        try:
            messages.append({"role": "user", "content": input("\nyou> ")})
        except (EOFError, KeyboardInterrupt):
            return
        agent_loop(client, model, messages, cwd, make_printer(console))


if __name__ == "__main__":
    main()
