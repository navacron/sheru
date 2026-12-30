"""Chapter 12: compaction.

Chapter 11's agent, which shortens the conversation when the next request would not fit,
instead of stopping: old tool results become one line each, and if that is not enough, the
model summarizes the older part. Type /context to see what fills the window, and /compact to
summarize now. Settings are read from model.toml, as in chapter 9. The conversation is saved to
.chapter12.jsonl.

    uv run chapters/12_compaction/agent.py
    uv run chapters/12_compaction/agent.py run "fix the failing test"   # one task
"""

import asyncio
import json
import os
import shlex
import signal
import sys
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from openai import AsyncOpenAI
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

SYSTEM = "You are a coding agent. Use your tools to do what the user asks. Reply briefly when done."
MAX_LINES = 500


# --- Chapter 8's async tools and hooks --------------------------------------------------------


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

    async def before_request(self, messages: list["Message"]) -> list["Message"]:
        """New: see the conversation before each request, and return what to send."""
        return messages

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


# --- Chapter 7's answer to cut-off calls ------------------------------------------------------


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


# --- Chapter 9's model profile ---------------------------------------------------------------


class Profile(BaseModel):
    """Settings for one model. Measure them with `check`; do not trust the defaults."""

    model_config = ConfigDict(extra="forbid")  # a misspelled setting is an error, not ignored

    model: str
    context_window: int = Field(32_768, ge=1024)  # what the server really keeps, in tokens
    max_output_tokens: int = Field(4_096, ge=16)
    extra_body: dict[str, Any] = {}  # server-specific settings, sent with every request


def load_profile(path: Path, model: str) -> Profile:
    settings = tomllib.loads(path.read_text()) if path.is_file() else {}
    return Profile.model_validate({"model": model} | settings)


async def ask(
    client: AsyncOpenAI,
    profile: Profile,
    messages: list[Message],
    show: Callable,
    tools: list[dict] = TOOLS,
) -> Assistant:
    reply = Reply(show)
    stream = await client.chat.completions.create(
        model=profile.model,
        messages=to_openai(messages),
        tools=tools,
        max_tokens=profile.max_output_tokens,
        extra_body=profile.extra_body,
        stream=True,
        stream_options={"include_usage": True},  # otherwise most servers send no counts
    )
    async with stream:  # closes the connection, even if we are cancelled part way
        async for chunk in stream:
            reply.add(chunk)
    return reply.finish()


# --- New: the context budget ------------------------------------------------------------------

CHARS_PER_TOKEN = 4  # a rough average for English and code; real tokenizers vary


class Budget:
    """How a context window is shared out. Everything is in tokens."""

    def __init__(self, profile: "Profile") -> None:
        self.window = profile.context_window
        # Room for the reply: a request whose input fills the window has none left.
        self.reserve = min(profile.max_output_tokens, 16_384, self.window // 4)
        self.usable = self.window - self.reserve
        # One tool result may take an eighth of what is usable, so no single file or log can
        # crowd out everything else.
        self.result_chars = self.usable // 8 * CHARS_PER_TOKEN
        # New: the most recent part, which is never shortened, and when to summarize.
        self.recent = min(20_000, self.usable // 3)
        self.summarize_above = self.usable * 6 // 10


def size(message: "Message") -> int:
    """Estimated tokens: characters / 4, plus a little for the message's own framing."""
    match message:
        case User() | ToolResult():
            chars = len(message.text)
        case Assistant():
            chars = len(message.text) + sum(
                len(c.name) + len(c.arguments) for c in message.tool_calls
            )
    return chars // CHARS_PER_TOKEN + 4


def fixed_tokens() -> int:
    """What every request carries before the conversation: the system prompt and tools."""
    return len(SYSTEM + json.dumps(TOOLS)) // CHARS_PER_TOKEN


def estimate(messages: list["Message"]) -> int:
    """Tokens the next request will take.

    The server counted the last request exactly, so only the messages since its reply are
    estimated. Before any reply, everything is estimated.
    """
    for index in range(len(messages) - 1, -1, -1):
        message = messages[index]
        if isinstance(message, Assistant) and message.usage.input_tokens:
            counted = message.usage.input_tokens + message.usage.output_tokens
            return counted + sum(size(m) for m in messages[index + 1 :])
    return fixed_tokens() + sum(size(m) for m in messages)


class ContextFull(Exception):
    """The next request would not fit, even after shortening."""


# --- New: compaction ----------------------------------------------------------------------------


def recent_start(messages: list["Message"], keep: int) -> int:
    """Where the newest `keep` tokens begin. Never on a tool result: a result must stay with the
    call that asked for it, or the server rejects the request."""
    total, start = 0, len(messages)
    while start > 0 and total + size(messages[start - 1]) <= keep:
        start -= 1
        total += size(messages[start])
    # Results at the very end have not been seen yet: the model asked for them and is waiting.
    # Keep them whole, with their call. Once it has replied, they are old like any other.
    if messages and isinstance(messages[-1], ToolResult):
        asked = [i for i, m in enumerate(messages) if isinstance(m, Assistant) and m.tool_calls]
        start = min(start, asked[-1]) if asked else start
    while 0 < start < len(messages) and isinstance(messages[start], ToolResult):
        start -= 1  # take in the reply that made the call
    return start


def elide(messages: list["Message"], keep: int) -> list["Message"]:
    """Step 1: replace tool results older than the recent part with one line each.

    The model keeps what it did and what it concluded, in its own replies, and can run a call
    again if it needs the details. Calls and results stay paired."""
    start = recent_start(messages, keep)
    calls = {c.id: c for m in messages if isinstance(m, Assistant) for c in m.tool_calls}
    result = []
    for index, message in enumerate(messages):
        if index < start and isinstance(message, ToolResult) and not message.text.startswith("["):
            call = calls.get(message.call_id)
            what = f"{call.name} {call.arguments[:60]}" if call else "tool"
            lines = message.text.count("\n") + 1
            message = ToolResult(call_id=message.call_id, text=f"[{what}: {lines} lines elided]")
        result.append(message)
    return result


SUMMARIZER = (
    "You summarize a coding agent's conversation so it can carry on without it. Write these "
    "sections, briefly: ## Goal (the user's request, in their words where possible), "
    "## Done (what was changed or found, with file names), ## State (what is true now: what "
    "works, what fails), ## Next (what remains). Keep exact names, paths, numbers and errors."
)
SUMMARY_HEADER = "[Summary of the conversation so far]"


def transcript(messages: list["Message"]) -> str:
    lines = []
    for message in messages:
        match message:
            case User():
                lines.append(f"User: {message.text}")
            case Assistant():
                calls = "".join(
                    f"\n  call {c.name} {c.arguments[:200]}" for c in message.tool_calls
                )
                lines.append(f"Agent: {message.text}{calls}")
            case ToolResult():
                lines.append(f"Result: {message.text[:2_000]}")
    return "\n".join(lines)


async def summarize(
    client: AsyncOpenAI, profile: "Profile", older: list["Message"], focus: str = ""
) -> str | None:
    """Step 2: ask the model for a summary of `older`. None if it failed or was cut off; then
    the conversation is kept as it is, since half a summary loses more than it saves."""
    previous = ""
    if older and isinstance(older[0], User) and older[0].text.startswith(SUMMARY_HEADER):
        previous = older[0].text.removeprefix(SUMMARY_HEADER).strip()
        older = older[1:]
    task = "Summarize this conversation."
    if previous:  # update the earlier summary, rather than summarizing a summary
        task = "Update this summary to cover the conversation since.\n\n"
        task += f"# Earlier summary\n\n{previous}"
    if focus:
        task += f" Keep in particular what matters for this: {focus}"
    budget = Budget(profile)
    request = [
        {"role": "system", "content": SUMMARIZER},
        {
            "role": "user",
            "content": f"{task}\n\n# Conversation\n\n{transcript(older)}"[: budget.usable * 3],
        },
    ]
    try:
        response = await client.chat.completions.create(
            model=profile.model,
            messages=request,
            max_tokens=min(4_096, budget.reserve),
            extra_body=profile.extra_body,
        )
    except Exception:  # a failed summary must not end the run
        return None
    choice = response.choices[0]
    if choice.finish_reason != "stop" or not (choice.message.content or "").strip():
        return None
    return choice.message.content.strip()


def with_summary(summary: str, recent: list["Message"]) -> list["Message"]:
    text = f"{SUMMARY_HEADER}\n\n{summary}"
    if recent and isinstance(recent[0], User):  # two user messages in a row: join them
        return [User(text=f"{text}\n\n{recent[0].text}"), *recent[1:]]
    return [User(text=text), *recent]


def without_counts(messages: list["Message"]) -> list["Message"]:
    """Clear the server's counts on the replies that were kept.

    Each counted the long history as it was. Trusted, the shortened conversation would still
    look full, and every request would shorten it again."""
    return [
        m.model_copy(update={"usage": Usage()}) if isinstance(m, Assistant) else m for m in messages
    ]


class ContextBudget(Hooks):
    def __init__(self, profile: "Profile") -> None:
        self.budget = Budget(profile)

    async def after_tool(self, name: str, args: BaseModel, output: str) -> str:
        limit = self.budget.result_chars
        if len(output) <= limit:
            return output
        if name == "bash":  # for commands the end matters most: errors and exit codes
            return f"[First {len(output) - limit} characters cut]\n{output[-limit:]}"
        return f"{output[:limit]}\n[Cut at {limit} of {len(output)} characters]"

    async def before_request(self, messages: list["Message"]) -> list["Message"]:
        used = estimate(messages)
        if used > self.budget.usable:
            raise ContextFull(
                f"The next request needs about {used:,} tokens, but only "
                f"{self.budget.usable:,} of the {self.budget.window:,} fit with room for a reply."
            )
        return messages


class Compactor(ContextBudget):
    """Chapter 11's budget, which shortens the conversation instead of refusing."""

    def __init__(self, client: AsyncOpenAI, profile: "Profile") -> None:
        super().__init__(profile)
        self.client = client
        self.profile = profile

    async def before_request(self, messages: list["Message"]) -> list["Message"]:
        if estimate(messages) <= self.budget.usable:
            return messages
        shorter = await self.shorten(messages)
        return await super().before_request(shorter)  # still too long: stop, as chapter 11 did

    async def shorten(
        self, messages: list["Message"], force: bool = False, focus: str = ""
    ) -> list["Message"]:
        keep = self.budget.recent
        result = elide(messages, keep)
        after = sum(size(m) for m in result) + fixed_tokens()
        if result != messages:
            print(f"\n[Context: old tool results elided, now about {after:,} tokens]")
        if force or after > self.budget.summarize_above:
            start = recent_start(result, keep if not force else min(keep, after // 4))
            summary = (
                await summarize(self.client, self.profile, result[:start], focus) if start else None
            )
            if summary is not None:
                result = with_summary(summary, result[start:])
                after = sum(size(m) for m in result) + fixed_tokens()
                print(f"[Context: older messages summarized, now about {after:,} tokens]")
            elif start:
                print("[Context: the summary failed, so the messages were kept]")
        return without_counts(result) if result != messages else messages


def context_report(messages: list["Message"], profile: "Profile") -> str:
    """What fills the window, for /context."""
    budget = Budget(profile)
    parts = {
        "System prompt": len(SYSTEM) // CHARS_PER_TOKEN,
        "Tool definitions": len(json.dumps(TOOLS)) // CHARS_PER_TOKEN,
        "Your messages": sum(size(m) for m in messages if isinstance(m, User)),
        "Replies and tool calls": sum(size(m) for m in messages if isinstance(m, Assistant)),
        "Tool results": sum(size(m) for m in messages if isinstance(m, ToolResult)),
    }
    lines = [f"Window {budget.window:,} tokens; {budget.reserve:,} kept free for the reply"]
    lines += [f"  {name:<24}{tokens:>8,}" for name, tokens in parts.items()]
    lines.append(f"  {'Next request, about':<24}{estimate(messages):>8,}")
    return "\n".join(lines)


# --- Chapter 9's loop, now asking its hooks before each request -------------------------------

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
    profile: Profile,
    messages: list[Message],
    cwd: Path,
    hooks: list[Hooks],
    on_message: Callable[[Message], None] = lambda message: None,
    show: Callable[[str, str], None] = lambda kind, text: None,
    on_replace: Callable[[list[Message]], None] = lambda messages: None,
) -> Assistant:
    def add(message: Message) -> None:
        messages.append(message)
        on_message(message)

    while True:
        sending = messages
        for hook in hooks:
            sending = await hook.before_request(sending)
        if sending is not messages:
            # New: the shorter conversation replaces the long one. Otherwise every request
            # would shorten the whole history again.
            messages[:] = sending
            on_replace(messages)
        reply = await ask(client, profile, messages, show)  # if cancelled here, nothing is added
        add(reply)
        if not reply.tool_calls:
            return reply
        await run_calls(reply, cwd, hooks, add)


async def run_once(client: AsyncOpenAI, profile: Profile, cwd: Path, task: str) -> Usage:
    """Do one task with no one at the keyboard, and return the tokens it took in total."""
    total = Usage()

    def count(message: Message) -> None:
        if isinstance(message, Assistant):
            for field in ("input_tokens", "cached_tokens", "output_tokens"):
                setattr(total, field, getattr(total, field) + getattr(message.usage, field))

    # No Permissions: no one could answer, and the folder is a copy made to be thrown away.
    hooks: list[Hooks] = [Compactor(client, profile)]
    try:
        await agent_loop(client, profile, [User(text=task)], cwd, hooks, count, show)
    except ContextFull as error:
        print(f"\n[Stopped: {error}]")
    # A benchmark cannot see the model's replies, so the agent reports its own tokens.
    (cwd / ".usage.json").write_text(total.model_dump_json())
    return total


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
    profile = load_profile(cwd / "model.toml", model)
    if sys.argv[1:2] == ["run"]:
        await run_once(client, profile, cwd, " ".join(sys.argv[2:]))
        return
    saved = cwd / ".chapter12.jsonl"
    compactor = Compactor(client, profile)
    hooks = [Permissions(cwd), compactor]
    messages = load(saved)
    print(f"{model} working in {cwd}. It asks before anything risky. /context shows what fills")
    print("the window, /compact summarizes now. Ctrl+D to quit.")
    if messages:
        print(f"Continuing {len(messages)} saved messages. Delete {saved.name} to start afresh.")

    def record(message: Message) -> None:
        save(saved, message)

    def replace(messages: list[Message]) -> None:
        """The file is only appended to, so after a compaction it is written again. Chapter 13
        keeps the original messages instead."""
        saved.write_text("".join(m.model_dump_json() + "\n" for m in messages))

    loop = asyncio.get_running_loop()
    while True:
        try:
            # Nothing else is running while you type, so it is fine for this to wait.
            text = input("\nyou> ")  # noqa: ASYNC250
        except (EOFError, KeyboardInterrupt):
            return
        if text.strip() == "/context":
            print(context_report(messages, profile))
            continue
        if text.strip().startswith("/compact"):
            focus = text.strip().removeprefix("/compact").strip()
            shorter = await compactor.shorten(messages, force=True, focus=focus)
            if shorter is not messages:
                messages[:] = shorter
                replace(messages)
            continue
        prompt = User(text=text)
        messages.append(prompt)
        record(prompt)
        work = asyncio.create_task(
            agent_loop(client, profile, messages, cwd, hooks, record, show, replace)
        )
        loop.add_signal_handler(signal.SIGINT, work.cancel)  # Ctrl+C now stops only the work
        try:
            reply = await work
        except asyncio.CancelledError:
            print("\n[Stopped. The conversation is still valid: ask something else.]")
            continue
        except ContextFull as error:
            print(f"\n[{error} Delete {saved.name} to start afresh.]")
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
