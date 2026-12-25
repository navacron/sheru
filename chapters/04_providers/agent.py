"""Chapter 4: one message format, many vendors.

WARNING: this runs shell commands written by a model, without asking you. It starts in an empty
temporary folder, but nothing stops a command from reaching the rest of your computer.

    uv run chapters/04_providers/agent.py                    # a local server
    SHERU_PROVIDER=anthropic SHERU_MODEL=... uv run chapters/04_providers/agent.py
"""

import json
import os
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SYSTEM = "You are a coding agent. Use bash to do what the user asks. Reply briefly when done."


# --- Our own format. The loop knows only this. ----------------------------------------------


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class User:
    text: str


@dataclass
class Assistant:
    text: str
    calls: list[ToolCall] = field(default_factory=list)
    input_tokens: int = 0  # everything the model read, cached or not
    output_tokens: int = 0


@dataclass
class ToolResult:
    call_id: str
    text: str


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict[str, Any]


Message = User | Assistant | ToolResult
Provider = Callable[[str, list[Message], list[Tool]], Assistant]

TOOLS = [
    Tool(
        name="bash",
        description="Run a shell command and return its output.",
        parameters={
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"],
        },
    )
]


# --- Adapter 1: OpenAI's format, which most local servers also speak ------------------------


def openai_provider(client: Any, model: str) -> Provider:
    def convert(message: Message) -> dict:
        match message:
            case User(text):
                return {"role": "user", "content": text}
            case ToolResult(call_id, text):
                return {"role": "tool", "tool_call_id": call_id, "content": text}
            case Assistant(text, calls):
                result: dict = {"role": "assistant", "content": text}
                if calls:
                    result["tool_calls"] = [
                        {
                            "id": c.id,
                            "type": "function",
                            "function": {"name": c.name, "arguments": json.dumps(c.arguments)},
                        }
                        for c in calls
                    ]
                return result

    def ask(system: str, messages: list[Message], tools: list[Tool]) -> Assistant:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system}, *map(convert, messages)],
            tools=[{"type": "function", "function": vars(tool)} for tool in tools],
        )
        reply = response.choices[0].message
        usage = getattr(response, "usage", None)
        return Assistant(
            text=reply.content or "",
            calls=[
                ToolCall(c.id, c.function.name, parse(c.function.arguments))
                for c in reply.tool_calls or []
            ],
            input_tokens=usage.prompt_tokens if usage else 0,
            output_tokens=usage.completion_tokens if usage else 0,
        )

    return ask


def parse(arguments: str) -> dict[str, Any]:
    """Arguments arrive as a JSON string. Small models sometimes get it wrong."""
    try:
        value = json.loads(arguments)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


# --- Adapter 2: Anthropic's format ----------------------------------------------------------


def anthropic_provider(client: Any, model: str) -> Provider:
    # Anthropic signs its thinking blocks and wants them back unchanged. Our format has no place
    # for them, so we keep each original reply here and send that instead.
    originals: dict[int, Any] = {}

    def convert(messages: list[Message]) -> list[dict]:
        result: list[dict] = []
        for message in messages:
            match message:
                case User(text):
                    result.append({"role": "user", "content": [{"type": "text", "text": text}]})
                case Assistant():
                    result.append({"role": "assistant", "content": originals[id(message)]})
                case ToolResult(call_id, text):
                    block = {"type": "tool_result", "tool_use_id": call_id, "content": text}
                    # All results of one turn go together in a single user message.
                    if result[-1]["role"] == "user":
                        result[-1]["content"].append(block)
                    else:
                        result.append({"role": "user", "content": [block]})
        return result

    def ask(system: str, messages: list[Message], tools: list[Tool]) -> Assistant:
        with client.messages.stream(
            model=model,
            max_tokens=16_000,
            system=system,  # not a message, as it is for OpenAI
            messages=convert(messages),
            tools=[
                {"name": t.name, "description": t.description, "input_schema": t.parameters}
                for t in tools
            ],
            cache_control={"type": "ephemeral"},  # reuse the part it has already read
        ) as stream:
            reply = stream.get_final_message()
        if reply.stop_reason not in ("end_turn", "tool_use"):
            raise RuntimeError(f"The model stopped early: {reply.stop_reason}")
        used = reply.usage
        cached = (used.cache_read_input_tokens or 0) + (used.cache_creation_input_tokens or 0)
        answer = Assistant(
            text="".join(b.text for b in reply.content if b.type == "text"),
            calls=[ToolCall(b.id, b.name, b.input) for b in reply.content if b.type == "tool_use"],
            input_tokens=used.input_tokens + cached,
            output_tokens=used.output_tokens,
        )
        originals[id(answer)] = reply.content
        return answer

    return ask


# --- The loop has no idea who it is talking to ----------------------------------------------


def agent_loop(ask: Provider, messages: list[Message], cwd: Path) -> Assistant:
    while True:
        reply = ask(SYSTEM, messages, TOOLS)
        messages.append(reply)
        if not reply.calls:
            return reply
        for call in reply.calls:
            messages.append(ToolResult(call.id, run_bash(call.arguments, cwd)))


def run_bash(arguments: dict[str, Any], cwd: Path) -> str:
    command = arguments.get("command")
    if not isinstance(command, str):
        return 'Error: expected arguments like {"command": "ls"}'
    print(f"$ {command}")
    try:
        done = subprocess.run(
            command, shell=True, cwd=cwd, capture_output=True, text=True, timeout=120
        )
    except subprocess.TimeoutExpired:
        return "Error: the command took longer than 120 seconds"
    return f"{(done.stdout + done.stderr)[-10_000:]}\n(exit code {done.returncode})"


def connect() -> tuple[Provider, str]:
    model = os.environ.get("SHERU_MODEL")
    if os.environ.get("SHERU_PROVIDER") == "anthropic":
        from anthropic import Anthropic

        if not model:
            raise SystemExit("Set SHERU_MODEL to an Anthropic model")
        return anthropic_provider(Anthropic(), model), model

    from openai import OpenAI

    client = OpenAI(
        base_url=os.environ.get("SHERU_BASE_URL", "http://localhost:11434/v1"),
        api_key=os.environ.get("SHERU_API_KEY", "not-needed"),
    )
    model = model or client.models.list().data[0].id
    return openai_provider(client, model), model


def main() -> None:
    ask, model = connect()
    cwd = Path(tempfile.mkdtemp(prefix="sheru-"))
    print(f"{model} working in {cwd}. Ctrl+D to quit.")
    messages: list[Message] = []
    while True:
        try:
            messages.append(User(input("\nyou> ")))
        except (EOFError, KeyboardInterrupt):
            return
        reply = agent_loop(ask, messages, cwd)
        print(f"{reply.text}\n({reply.input_tokens} tokens in, {reply.output_tokens} out)")


if __name__ == "__main__":
    main()
