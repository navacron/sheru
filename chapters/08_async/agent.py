"""Chapter 8: async.

Works in the folder you start it from, and asks before risky actions, as chapter 5 does. The
conversation is saved to .chapter8.jsonl in that folder. Start again there to continue it.
Ctrl+C stops the current request or command; Ctrl+C again, at the prompt, quits.

    uv run chapters/08_async/agent.py
"""

import asyncio
import os
import shlex
import signal
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from openai import AsyncOpenAI
from pydantic import BaseModel, Field, TypeAdapter, ValidationError

SYSTEM = "You are a coding agent. Use your tools to do what the user asks. Reply briefly when done."
MAX_LINES = 500


# --- Chapter 5's tools and hooks, now written with async def ----------------------------------


class Read(BaseModel):
    """Read a text file. Long files are cut; use offset to continue."""

    path: str
    offset: int = Field(1, ge=1, description="First line to return")


async def read(args: Read, cwd: Path) -> str:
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


async def write(args: Write, cwd: Path) -> str:
    path = cwd / args.path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(args.content)
    return f"Wrote {args.path}"


class Edit(BaseModel):
    """Replace text in a file. `old` must match exactly one place."""

    path: str
    old: str = Field(min_length=1)
    new: str


async def edit(args: Edit, cwd: Path) -> str:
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


async def bash(args: Bash, cwd: Path) -> str:
    process = await asyncio.create_subprocess_shell(
        args.command,
        cwd=cwd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        start_new_session=True,  # its own process group, so we can stop it and its children
    )
    try:
        output, _ = await asyncio.wait_for(process.communicate(), timeout=120)
    finally:
        if process.returncode is None:  # still running: timed out, or we were cancelled
            os.killpg(process.pid, signal.SIGKILL)
            await process.wait()
    return f"{output.decode(errors='replace')}\n(exit code {process.returncode})"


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


class Hooks:
    """Does nothing. A feature overrides only the methods it needs."""

    async def before_tool(self, name: str, args: BaseModel) -> str | None:
        """Return None to let the call run, or a reason to refuse it."""
        return None

    async def after_tool(self, name: str, args: BaseModel, output: str) -> str:
        """Return the output the model will see."""
        return output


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

    async def before_tool(self, name: str, args: BaseModel) -> str | None:
        reason = needs_asking(self.cwd, name, args)
        if reason is None:
            return None
        question = f"\nAllow {name} {args.model_dump()}? It asks because {reason}. [y/N] "
        try:
            # This pauses everything else until you answer, which also stops two parallel
            # calls from asking at once. Ctrl+C takes effect after you answer.
            answer = self.ask(question)
        except EOFError:  # no one to answer, so the answer is no
            answer = ""
        return None if answer.strip().lower() in ("y", "yes") else "The user said no"


class OutputCap(Hooks):
    def __init__(self, max_chars: int = 10_000) -> None:
        self.max_chars = max_chars

    async def after_tool(self, name: str, args: BaseModel, output: str) -> str:
        if len(output) <= self.max_chars:
            return output
        # For commands the end matters most: that is where errors and exit codes are.
        return f"[First {len(output) - self.max_chars} characters cut]\n{output[-self.max_chars :]}"


# --- Chapter 7's messages ---------------------------------------------------------------------


class ToolCall(BaseModel):
    id: str
    name: str
    arguments: str  # JSON text, exactly as the model sent it


class User(BaseModel):
    role: Literal["user"] = "user"
    text: str


class Usage(BaseModel):
    input_tokens: int = 0  # including cached ones
    cached_tokens: int = 0
    output_tokens: int = 0


class Assistant(BaseModel):
    role: Literal["assistant"] = "assistant"
    thinking: str = ""  # the model's reasoning: shown to you, never sent back
    text: str = ""
    tool_calls: list[ToolCall] = []
    stop: Literal["stop", "tool_calls", "length"] = "stop"
    usage: Usage = Usage()


class ToolResult(BaseModel):
    role: Literal["tool"] = "tool"
    call_id: str
    text: str


Message = User | Assistant | ToolResult
# Validates data into whichever of the three classes its `role` matches.
MESSAGE: TypeAdapter[Message] = TypeAdapter(Message)


# --- Chapter 7's Reply, unchanged -------------------------------------------------------------


class Reply:
    """Collects a stream of chunks into one Assistant message."""

    def __init__(self, show: Callable[[str, str], None]) -> None:
        self.show = show  # show(kind, text), with kind "text" or "thinking"
        self.thinking = ""
        self.text = ""
        self.calls: list[dict] = []  # partial calls, in the order they started
        self.finish_reason: str | None = None
        self.usage = Usage()

    def add(self, chunk: Any) -> None:
        if chunk.usage:  # sent last, in a chunk with no choices, if we asked for it
            details = chunk.usage.prompt_tokens_details
            self.usage = Usage(
                input_tokens=chunk.usage.prompt_tokens or 0,
                cached_tokens=(details and details.cached_tokens) or 0,
                output_tokens=chunk.usage.completion_tokens or 0,
            )
        for choice in chunk.choices:
            self.finish_reason = choice.finish_reason or self.finish_reason
            delta = choice.delta
            # Not in OpenAI's format, so the library keeps it among the extra fields.
            extra = delta.model_extra or {}
            thinking = extra.get("reasoning_content") or extra.get("reasoning")
            if isinstance(thinking, str):
                self.thinking += thinking
                self.show("thinking", thinking)
            if delta.content:
                self.text += delta.content
                self.show("text", delta.content)
            for part in delta.tool_calls or []:
                self.add_call(part)

    def add_call(self, part: Any) -> None:
        call = next((c for c in reversed(self.calls) if c["index"] == part.index), None)
        # Some servers number every call 0. A different id then means a new call.
        if call is None or (part.id and call["id"] and part.id != call["id"]):
            call = {"index": part.index, "id": part.id, "name": "", "arguments": ""}
            self.calls.append(call)
        call["id"] = call["id"] or part.id
        if part.function:
            call["name"] = call["name"] or part.function.name or ""
            call["arguments"] += part.function.arguments or ""

    def finish(self) -> Assistant:
        if self.finish_reason is None:
            raise ConnectionError("The stream ended before the reply was complete")
        calls = [
            ToolCall(
                id=c["id"] or f"call_{uuid4().hex[:8]}",  # some servers send none
                name=c["name"],
                arguments=c["arguments"] or "{}",
            )
            for c in self.calls
        ]
        # Some servers say "stop" even when they sent tool calls.
        stop = "length" if self.finish_reason == "length" else "tool_calls" if calls else "stop"
        return Assistant(
            thinking=self.thinking, text=self.text, tool_calls=calls, stop=stop, usage=self.usage
        )


# --- Chapter 6's conversions and saved file ---------------------------------------------------


def to_openai(messages: list[Message]) -> list[dict]:
    out: list[dict] = [{"role": "system", "content": SYSTEM}]
    for message in messages:
        match message:
            case User():
                out.append({"role": "user", "content": message.text})
            case Assistant():
                entry: dict = {"role": "assistant", "content": message.text or None}
                # Send thinking back. Without it the model sees past turns with no reasoning and
                # stops planning. reasoning_content is the field local servers' templates read.
                if message.thinking:
                    entry["reasoning_content"] = message.thinking
                if message.tool_calls:
                    entry["tool_calls"] = [
                        {
                            "id": c.id,
                            "type": "function",
                            "function": {"name": c.name, "arguments": c.arguments},
                        }
                        for c in message.tool_calls
                    ]
                out.append(entry)
            case ToolResult():
                out.append(
                    {"role": "tool", "tool_call_id": message.call_id, "content": message.text}
                )
    return out


def save(path: Path, message: Message) -> None:
    with path.open("a") as file:
        file.write(message.model_dump_json() + "\n")


def load(path: Path) -> list[Message]:
    if not path.is_file():
        return []
    return [MESSAGE.validate_json(line) for line in path.read_text().splitlines() if line]


# --- New: the loop, written with async --------------------------------------------------------


async def run_tool(name: str, arguments: str, cwd: Path, hooks: list[Hooks]) -> str:
    if name not in REGISTRY:
        return f"Error: no tool named {name}. Available: {', '.join(REGISTRY)}"
    args_model, function = REGISTRY[name]
    try:
        args = args_model.model_validate_json(arguments)
    except ValidationError as error:
        problems = [f"{'.'.join(map(str, p['loc']))}: {p['msg']}" for p in error.errors()]
        return f"Error: invalid arguments: {'; '.join(problems)}"
    for hook in hooks:
        refusal = await hook.before_tool(name, args)
        if refusal is not None:
            return f"Error: not run. {refusal}"  # the first refusal wins
    try:
        output = await function(args, cwd)
    except Exception as error:
        output = f"Error: {type(error).__name__}: {error}"
    for hook in hooks:
        output = await hook.after_tool(name, args, output)
    return output


CUT_OFF = (
    "Not run: your reply was cut off at the output limit, so the arguments may be incomplete. "
    "Send the call again, in smaller pieces if it is long."
)


async def ask(
    client: AsyncOpenAI, model: str, messages: list[Message], show: Callable
) -> Assistant:
    reply = Reply(show)
    stream = await client.chat.completions.create(
        model=model,
        messages=to_openai(messages),
        tools=TOOLS,
        stream=True,
        stream_options={"include_usage": True},  # otherwise most servers send no counts
    )
    async with stream:  # closes the connection, even if we are cancelled part way
        async for chunk in stream:
            reply.add(chunk)
    return reply.finish()


PARALLEL = {"read"}  # tools that change nothing, so several calls can run at once


async def run_calls(
    reply: Assistant, cwd: Path, hooks: list[Hooks], add: Callable[[Message], None]
) -> None:
    """Run every call in `reply`, and add exactly one result for each, in order."""
    outputs = {call.id: "Error: cancelled before it finished" for call in reply.tool_calls}

    async def run(call: ToolCall) -> None:
        print(f"\n[{call.name}] {call.arguments[:100]}")
        if reply.stop == "length":
            outputs[call.id] = CUT_OFF
        else:
            outputs[call.id] = await run_tool(call.name, call.arguments, cwd, hooks)

    try:
        if all(call.name in PARALLEL for call in reply.tool_calls):
            async with asyncio.TaskGroup() as group:  # waits for all of them
                for call in reply.tool_calls:
                    group.create_task(run(call))
        else:
            for call in reply.tool_calls:
                await run(call)
    finally:
        # Runs even when cancelled: a call with no result would make the next request fail.
        for call in reply.tool_calls:
            add(ToolResult(call_id=call.id, text=outputs[call.id]))


async def agent_loop(
    client: AsyncOpenAI,
    model: str,
    messages: list[Message],
    cwd: Path,
    hooks: list[Hooks],
    on_message: Callable[[Message], None] = lambda message: None,
    show: Callable[[str, str], None] = lambda kind, text: None,
) -> Assistant:
    def add(message: Message) -> None:
        messages.append(message)
        on_message(message)

    while True:
        reply = await ask(client, model, messages, show)  # if cancelled here, nothing is added
        add(reply)
        if not reply.tool_calls:
            return reply
        await run_calls(reply, cwd, hooks, add)


def show(kind: str, text: str) -> None:
    if kind == "thinking":
        text = f"\033[2m{text}\033[0m"  # dim, then back to normal
    print(text, end="", flush=True)


async def main() -> None:
    client = AsyncOpenAI(
        base_url=os.environ.get("SHERU_BASE_URL", "http://localhost:11434/v1"),
        api_key=os.environ.get("SHERU_API_KEY", "not-needed"),
    )
    model = os.environ.get("SHERU_MODEL") or (await client.models.list()).data[0].id
    cwd = Path.cwd()
    saved = cwd / ".chapter8.jsonl"
    hooks = [Permissions(cwd), OutputCap()]
    messages = load(saved)
    print(f"{model} working in {cwd}. It asks before anything risky. Ctrl+D to quit.")
    if messages:
        print(f"Continuing {len(messages)} saved messages. Delete {saved.name} to start afresh.")

    def record(message: Message) -> None:
        save(saved, message)

    loop = asyncio.get_running_loop()
    while True:
        try:
            # Nothing else is running while you type, so it is fine for this to wait.
            prompt = User(text=input("\nyou> "))  # noqa: ASYNC250
        except (EOFError, KeyboardInterrupt):
            return
        messages.append(prompt)
        record(prompt)
        work = asyncio.create_task(agent_loop(client, model, messages, cwd, hooks, record, show))
        loop.add_signal_handler(signal.SIGINT, work.cancel)  # Ctrl+C now stops only the work
        try:
            reply = await work
        except asyncio.CancelledError:
            print("\n[Stopped. The conversation is still valid: ask something else.]")
            continue
        finally:
            loop.remove_signal_handler(signal.SIGINT)  # Ctrl+C at the prompt quits again
        tokens = reply.usage
        print(f"\n[{tokens.input_tokens} in, {tokens.cached_tokens} of them cached, ", end="")
        print(
            f"{tokens.output_tokens} out]",
            "Cut off at the limit." if reply.stop == "length" else "",
        )


if __name__ == "__main__":
    asyncio.run(main())
