"""Chapter 17: MCP.

Chapter 16's agent, with tools from other programs. An MCP server is a program that offers tools;
mcp.json says how to start each one. Declaring every tool of every server would make each
request longer, so the agent gets one tool, `mcp`: search for a tool, describe it, call it. The
request stays the same size whether a server has 5 tools or 100. The session is saved to
.chapter17.jsonl.

    uv run chapters/17_mcp/agent.py --mcp
    uv run chapters/17_mcp/agent.py --mcp run "what is the weather in Oslo?"   # one task
"""

import asyncio
import hashlib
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

from jsonschema import Draft202012Validator
from mcp import Client, StdioServerParameters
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
    if isinstance(args, Advice):
        return None  # it changes nothing; the advisor asks once itself, before data leaves
    if isinstance(args, Task):
        return None  # each of the child's own calls is checked instead
    if isinstance(args, UseMcp):
        # New: finding a tool only reads the server's list. Running one may do anything, and
        # what the server says about its own tool grants nothing.
        if args.action != "call":
            return None
        return f"it runs {args.tool} on the {args.server} MCP server"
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


def inside_any(cwd: Path, path: str, folders: tuple[Path, ...]) -> bool:
    target = (cwd / Path(path).expanduser()).resolve()
    return any(target.is_relative_to(folder) for folder in folders)


class Permissions(Hooks):
    def __init__(
        self, cwd: Path, ask: Callable[[str], str] = input, readable: tuple[Path, ...] = ()
    ) -> None:
        self.cwd = cwd
        self.ask = ask  # tests pass a function instead of the keyboard
        self.readable = readable  # new: folders outside cwd that read may use, such as skills

    async def before_tool(self, name: str, args: BaseModel) -> str | None:
        if isinstance(args, Read) and inside_any(self.cwd, args.path, self.readable):
            return None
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


# --- Chapter 6's conversions ------------------------------------------------------------------


def to_openai(messages: list[Message], system: str = SYSTEM) -> list[dict]:
    out: list[dict] = [{"role": "system", "content": system}]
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


# --- New: a session, as an append-only tree ----------------------------------------------------


class Entry(BaseModel):
    """One line of the session file. `parent` is the entry before it in its conversation."""

    id: str = Field(default_factory=lambda: uuid4().hex[:8])
    parent: str | None
    kind: Literal["message", "compaction", "head"]
    message: Message | None = None  # kind "message"
    messages: list[Message] = []  # kind "compaction": the conversation that replaces the path
    head: str | None = None  # kind "head": continue from this entry, as /tree does


INTERRUPTED = "Interrupted: the agent stopped before this call finished. Run it again if needed."


class Session:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.entries: dict[str, Entry] = {}
        self.head: str | None = None
        if path.is_file():
            lines = [line for line in path.read_text().splitlines() if line.strip()]
            for number, line in enumerate(lines, 1):
                try:
                    entry = Entry.model_validate_json(line)
                except ValidationError:
                    if number < len(lines):
                        raise  # damage in the middle is not a crash: say so
                    # A crash while writing leaves half a line at the end. Drop it.
                    print(f"[Ignored the last line of {path.name}: it was not finished]")
                    continue
                self._apply(entry)

    def _apply(self, entry: Entry) -> None:
        if entry.kind == "head":
            self.head = entry.head  # a move, not part of any conversation
            return
        self.entries[entry.id] = entry
        self.head = entry.id

    def _append(self, entry: Entry) -> Entry:
        with self.path.open("a") as file:  # written before anything else happens
            file.write(entry.model_dump_json() + "\n")
        self._apply(entry)
        return entry

    def add(self, message: Message) -> None:
        self._append(Entry(parent=self.head, kind="message", message=message))

    def replace(self, messages: list[Message]) -> None:
        """A compaction: the new conversation, as one entry. The old messages stay in the file."""
        self._append(Entry(parent=self.head, kind="compaction", messages=list(messages)))

    def path_to_head(self) -> list[Entry]:
        entries, current = [], self.head
        while current is not None:
            entry = self.entries[current]
            entries.append(entry)
            current = entry.parent
        return entries[::-1]

    def messages(self) -> list[Message]:
        """The conversation at the head: messages in order, with compactions applied."""
        messages: list[Message] = []
        for entry in self.path_to_head():
            if entry.kind == "message" and entry.message is not None:
                messages.append(entry.message)
            elif entry.kind == "compaction":
                messages = list(entry.messages)
        return answered(messages)

    def prompts(self) -> list[Entry]:
        """Your messages on the current path, for /tree."""
        return [
            e for e in self.path_to_head() if e.kind == "message" and isinstance(e.message, User)
        ]

    def go_back(self, entry: Entry) -> None:
        """Continue from just before `entry`. Its branch stays in the file."""
        self._append(Entry(parent=None, kind="head", head=entry.parent))


def answered(messages: list[Message]) -> list[Message]:
    """Give every call a result. A crash between a call and its result leaves one without,
    and every server rejects that conversation."""
    result: list[Message] = []
    index = 0
    while index < len(messages):
        message = messages[index]
        result.append(message)
        index += 1
        if not isinstance(message, Assistant) or not message.tool_calls:
            continue
        found = set()
        while index < len(messages) and isinstance(messages[index], ToolResult):
            found.add(messages[index].call_id)
            result.append(messages[index])
            index += 1
        for call in message.tool_calls:
            if call.id not in found:
                result.append(ToolResult(call_id=call.id, text=INTERRUPTED))
    return result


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
    system: str = SYSTEM,
) -> Assistant:
    reply = Reply(show)
    stream = await client.chat.completions.create(
        model=profile.model,
        messages=to_openai(messages, system),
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


def fixed_tokens(system: str = SYSTEM) -> int:
    """What every request carries before the conversation: the system prompt and tools."""
    return len(system + json.dumps(TOOLS)) // CHARS_PER_TOKEN


def estimate(messages: list["Message"], system: str = SYSTEM) -> int:
    """Tokens the next request will take.

    The server counted the last request exactly, so only the messages since its reply are
    estimated. Before any reply, everything is estimated.
    """
    for index in range(len(messages) - 1, -1, -1):
        message = messages[index]
        if isinstance(message, Assistant) and message.usage.input_tokens:
            counted = message.usage.input_tokens + message.usage.output_tokens
            return counted + sum(size(m) for m in messages[index + 1 :])
    return fixed_tokens(system) + sum(size(m) for m in messages)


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
    def __init__(self, profile: "Profile", system: str = SYSTEM) -> None:
        self.budget = Budget(profile)
        self.system = system

    async def after_tool(self, name: str, args: BaseModel, output: str) -> str:
        limit = self.budget.result_chars
        if len(output) <= limit:
            return output
        if name == "bash":  # for commands the end matters most: errors and exit codes
            return f"[First {len(output) - limit} characters cut]\n{output[-limit:]}"
        return f"{output[:limit]}\n[Cut at {limit} of {len(output)} characters]"

    async def before_request(self, messages: list["Message"]) -> list["Message"]:
        used = estimate(messages, self.system)
        if used > self.budget.usable:
            raise ContextFull(
                f"The next request needs about {used:,} tokens, but only "
                f"{self.budget.usable:,} of the {self.budget.window:,} fit with room for a reply."
            )
        return messages


class Compactor(ContextBudget):
    """Chapter 11's budget, which shortens the conversation instead of refusing."""

    def __init__(self, client: AsyncOpenAI, profile: "Profile", system: str = SYSTEM) -> None:
        super().__init__(profile, system)
        self.client = client
        self.profile = profile

    async def before_request(self, messages: list["Message"]) -> list["Message"]:
        if estimate(messages, self.system) <= self.budget.usable:
            return messages
        shorter = await self.shorten(messages)
        return await super().before_request(shorter)  # still too long: stop, as chapter 11 did

    async def shorten(
        self, messages: list["Message"], force: bool = False, focus: str = ""
    ) -> list["Message"]:
        keep = self.budget.recent
        result = elide(messages, keep)
        after = sum(size(m) for m in result) + fixed_tokens(self.system)
        if result != messages:
            print(f"\n[Context: old tool results elided, now about {after:,} tokens]")
        if force or after > self.budget.summarize_above:
            start = recent_start(result, keep if not force else min(keep, after // 4))
            summary = (
                await summarize(self.client, self.profile, result[:start], focus) if start else None
            )
            if summary is not None:
                result = with_summary(summary, result[start:])
                after = sum(size(m) for m in result) + fixed_tokens(self.system)
                print(f"[Context: older messages summarized, now about {after:,} tokens]")
            elif start:
                print("[Context: the summary failed, so the messages were kept]")
        return without_counts(result) if result != messages else messages


def context_report(messages: list["Message"], profile: "Profile", system: str = SYSTEM) -> str:
    """What fills the window, for /context."""
    budget = Budget(profile)
    parts = {
        "System prompt": len(SYSTEM) // CHARS_PER_TOKEN,
        "Skills, notes, servers": (len(system) - len(SYSTEM)) // CHARS_PER_TOKEN,
        "Tool definitions": len(json.dumps(TOOLS)) // CHARS_PER_TOKEN,
        "Your messages": sum(size(m) for m in messages if isinstance(m, User)),
        "Replies and tool calls": sum(size(m) for m in messages if isinstance(m, Assistant)),
        "Tool results": sum(size(m) for m in messages if isinstance(m, ToolResult)),
    }
    lines = [f"Window {budget.window:,} tokens; {budget.reserve:,} kept free for the reply"]
    lines += [f"  {name:<24}{tokens:>8,}" for name, tokens in parts.items()]
    lines.append(f"  {'Next request, about':<24}{estimate(messages, system):>8,}")
    return "\n".join(lines)


# --- New: skills, trust and notes --------------------------------------------------------------

USER_SKILLS = Path("~/.config/sheru/skills").expanduser()
PROJECT_SKILLS = Path(".sheru/skills")
NOTES = Path(".sheru/notes.md")
TRUSTED = Path("~/.cache/sheru-chapters/trusted.json").expanduser()  # not in the project
NOTES_LINES = 100


class Skill(BaseModel):
    name: str
    description: str
    path: Path  # its SKILL.md


def parse_skill(path: Path) -> Skill | None:
    """Read `name:` and `description:` between the `---` lines at the top of a SKILL.md."""
    lines = path.read_text(errors="replace").splitlines()
    fields: dict[str, str] = {}
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            key, _, value = line.partition(":")
            fields[key.strip().lower()] = value.strip().strip("\"'")
    if not fields.get("description"):
        return None  # without one the model cannot tell when to use it
    return Skill(
        name=fields.get("name") or path.parent.name, description=fields["description"], path=path
    )


def find_skills(folder: Path) -> list[Skill]:
    found = (parse_skill(path) for path in sorted(folder.glob("*/SKILL.md")))
    return [skill for skill in found if skill is not None]


def fingerprint(cwd: Path) -> str | None:
    """A hash of the project's skill files: trust is for these files, as they are now."""
    files = sorted(p for p in (cwd / PROJECT_SKILLS).rglob("*") if p.is_file())
    if not files:
        return None
    digest = hashlib.sha256()
    for path in files:
        digest.update(str(path.relative_to(cwd)).encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def is_trusted(cwd: Path, trusted: Path = TRUSTED) -> bool:
    known = json.loads(trusted.read_text()) if trusted.is_file() else {}
    return fingerprint(cwd) is not None and known.get(str(cwd.resolve())) == fingerprint(cwd)


def trust(cwd: Path, trusted: Path = TRUSTED) -> None:
    known = json.loads(trusted.read_text()) if trusted.is_file() else {}
    known[str(cwd.resolve())] = fingerprint(cwd)
    trusted.parent.mkdir(parents=True, exist_ok=True)
    trusted.write_text(json.dumps(known, indent=2))


def ask_trust(cwd: Path) -> None:
    question = (
        f"This folder has skills in {PROJECT_SKILLS}. Read them first if you did not write "
        "them. Trust it? [y/N] "
    )
    try:
        answer = input(question)
    except EOFError:
        answer = ""
    if answer.strip().lower() in ("y", "yes"):
        trust(cwd)


def system_prompt(
    skills: list[Skill],
    notes: Path | None = None,
    advisor: "Advisor | None" = None,
    mcp: "Mcp | None" = None,
) -> str:
    """Chapter 1's prompt, one line per skill, the project's notes if on, the advisor, then
    one line per MCP server."""
    parts = [SYSTEM]
    if skills:
        lines = ["Skills: when a task matches one, read its SKILL.md before you start."]
        lines += [f"- {s.name}: {' '.join(s.description.split())} ({s.path})" for s in skills]
        parts.append("\n".join(lines))
    if notes is not None:
        text = (
            f"Notes: keep facts worth remembering between sessions in {NOTES}: build and test "
            "commands, conventions, decisions. Edit it when you learn one."
        )
        if notes.is_file():
            lines = notes.read_text(errors="replace").splitlines()
            text += "\nCurrent notes:\n" + "\n".join(lines[:NOTES_LINES])
        parts.append(text)
    if advisor is not None:
        parts.append(ADVISOR_LINES.format(max_calls=advisor.max_calls))
    if mcp is not None:
        parts.append(mcp.prompt_lines())
    return "\n\n".join(parts)


# --- New: the advisor ------------------------------------------------------------------------

ADVISOR_SYSTEM = (
    "You advise a coding agent that is working on a task. You see its conversation so far: "
    "the user's request, its tool calls and their results. You cannot run tools. Reply in at "
    "most a few short paragraphs: what is going wrong or is missing, and the next steps. Be "
    "specific: name files, functions and commands. If the work is right, say so briefly."
)
ADVISOR_LINES = (
    "Advisor: the advisor tool asks a stronger model for advice. It sees this conversation. "
    "Call it before a hard change, when you are stuck, and before you finish; at most "
    "{max_calls} times per user message."
)
ADVISOR_REPLY_TOKENS = 1_500  # advice should be short, and the stronger model costs more


class Advice(BaseModel):
    """Ask the advisor, a stronger model, for advice on the task. It sees the conversation."""

    question: str = Field("", description="What you want to know, if anything in particular")


def fit(text: str, chars: int) -> str:
    """Keep the start, which has the task, and the end, which has the latest work."""
    if len(text) <= chars:
        return text
    head = min(4_000, chars // 4)
    gap = "\n[... the middle of the conversation is left out ...]\n"
    return text[:head] + gap + text[-(chars - head - len(gap)) :]


class Advisor:
    def __init__(
        self,
        client: AsyncOpenAI,
        profile: Profile,
        messages: list["Message"],
        max_calls: int = 3,
        confirm: Callable[[], bool] | None = None,
    ) -> None:
        self.client = client
        self.profile = profile
        self.messages = messages  # the agent's own list, so the advisor sees it as it grows
        self.max_calls = max_calls
        self.confirm = confirm  # asked once, if the conversation would leave this computer
        self.allowed: bool | None = None if confirm else True
        self.calls = 0  # since the last user message
        self.usage = Usage()  # all advisor calls, kept apart from the working model's

    def new_message(self) -> None:
        self.calls = 0

    async def ask(self, args: Advice, cwd: Path) -> str:
        if self.allowed is None:
            self.allowed = self.confirm()
        if not self.allowed:
            return "Error: the user did not allow the advisor. Continue without it."
        if self.calls >= self.max_calls:
            return f"Error: the advisor was asked {self.calls} times for this message already."
        self.calls += 1
        budget = Budget(self.profile)
        room = (budget.usable - len(ADVISOR_SYSTEM) // CHARS_PER_TOKEN - 100) * CHARS_PER_TOKEN
        question = args.question or "How is it going, and what should I do next?"
        # The conversation ends with the reply that made this call, so the advisor sees
        # what the agent was thinking when it asked.
        conversation = transcript(self.messages)
        content = f"# Conversation\n\n{fit(conversation, room - len(question))}"
        content += f"\n\n# The agent asks\n\n{question}"
        try:
            response = await self.client.chat.completions.create(
                model=self.profile.model,
                messages=[
                    {"role": "system", "content": ADVISOR_SYSTEM},
                    {"role": "user", "content": content},
                ],
                max_tokens=min(ADVISOR_REPLY_TOKENS, budget.reserve),
                extra_body=self.profile.extra_body,
            )  # no tools: the advisor advises, and the working model acts
        except Exception as error:  # a failed call is a tool error, not the end of the run
            return f"Error: the advisor failed: {type(error).__name__}: {error}"
        if response.usage:
            self.usage.input_tokens += response.usage.prompt_tokens
            self.usage.output_tokens += response.usage.completion_tokens
        choice = response.choices[0]
        advice = (choice.message.content or "").strip() or "(The advisor gave no advice.)"
        if choice.finish_reason == "length":
            advice += " [cut off at the length limit]"
        return advice


def add_advisor(advisor: Advisor) -> None:
    """One more tool, as in chapter 2: an entry in the registry and its description."""
    REGISTRY["advisor"] = (Advice, advisor.ask)
    TOOLS.append(describe("advisor", Advice))


# --- New: subagents ---------------------------------------------------------------------------

CHILD_LINES = {
    "explore": (
        "You are exploring this project for another agent, which gave you the task below. You can "
        "read files and run read-only commands; anything else is refused. Your final reply is all "
        "that agent will see: answer fully, and name the files and lines that matter."
    ),
    "worker": (
        "You are doing one task for another agent, which cannot see your work. Do it, then reply "
        "with what you changed, how you checked it, and anything left undone."
    ),
}
EXPLORE_TOOLS = {"read", "bash"}
WORKER_TOOLS = {"read", "write", "edit", "bash"}  # not task: one level only
CHILD_TURNS = 30
ANSWER_CHARS = 8_000  # about 2,000 tokens: the most of a child's answer the parent sees


class Task(BaseModel):
    """Hand a task to a fresh agent, which returns only its final answer.
    It does not see this conversation: put everything it needs in the prompt.
    explore only reads, for finding things; worker can also change files, for a self-contained
    change."""

    agent: Literal["explore", "worker"]
    prompt: str = Field(description="The whole task, with what the agent needs to know")


class TooManyTurns(Exception):
    pass


class ChildRules(Hooks):
    """What a child may do: only its own tools, and for explore, only what needs no asking."""

    def __init__(self, cwd: Path, allowed: set[str], read_only: bool, turns: int) -> None:
        self.cwd, self.allowed, self.read_only, self.turns = cwd, allowed, read_only, turns

    async def before_request(self, messages: list["Message"]) -> list["Message"]:
        if self.turns == 0:
            raise TooManyTurns
        self.turns -= 1
        return messages

    async def before_tool(self, name: str, args: BaseModel) -> str | None:
        if name not in self.allowed:
            return f"this agent cannot use {name}"
        if self.read_only:  # chapter 5's read-only rule, with "no" instead of a question
            reason = needs_asking(self.cwd, name, args)
            if reason is not None:
                return f"an explore agent only reads, and this needs asking: {reason}"
        return None


class Subagents:
    def __init__(self, client: AsyncOpenAI, profile: Profile, parent_hooks: list[Hooks]) -> None:
        self.client = client
        self.profile = profile
        self.parent_hooks = parent_hooks  # a worker asks through the parent's permissions
        self.usage = Usage()  # all children together, kept apart from the parent's
        self.tasks = 0

    async def run(self, args: Task, cwd: Path) -> str:
        self.tasks += 1
        explore = args.agent == "explore"
        allowed = EXPLORE_TOOLS if explore else WORKER_TOOLS
        tools = [tool for tool in TOOLS if tool["function"]["name"] in allowed]
        system = f"{SYSTEM}\n\n{CHILD_LINES[args.agent]}"
        rules = ChildRules(cwd, allowed, read_only=explore, turns=CHILD_TURNS)
        hooks = [rules] + ([] if explore else self.parent_hooks)
        hooks.append(Compactor(self.client, self.profile, system))  # its own window
        messages: list[Message] = [User(text=args.prompt)]  # the fresh context: nothing else

        def count(message: Message) -> None:
            if isinstance(message, Assistant):
                for field in ("input_tokens", "cached_tokens", "output_tokens"):
                    value = getattr(self.usage, field) + getattr(message.usage, field)
                    setattr(self.usage, field, value)

        print(f"\n[{args.agent} starts: {' '.join(args.prompt.split())[:80]}]")
        try:
            reply = await agent_loop(
                self.client, self.profile, messages, cwd, hooks, count, system=system, tools=tools
            )
        except TooManyTurns:
            last = next((m.text for m in reversed(messages) if isinstance(m, Assistant)), "")
            return f"Error: the {args.agent} agent stopped after {CHILD_TURNS} turns. {last}"
        except ContextFull as error:
            return f"Error: the {args.agent} agent ran out of room: {error}"
        print(f"\n[{args.agent} done]")
        answer = reply.text.strip() or "Error: the agent gave no answer."
        if len(answer) > ANSWER_CHARS:
            answer = answer[:ANSWER_CHARS] + "\n[the rest of the answer was cut off]"
        return answer


def add_subagents(subagents: Subagents) -> None:
    """One more tool, as the advisor was."""
    REGISTRY["task"] = (Task, subagents.run)
    TOOLS.append(describe("task", Task))


# --- New: MCP ----------------------------------------------------------------------------------

MCP_FILE = Path(os.environ.get("SHERU_MCP_FILE", "~/.config/sheru/mcp.json")).expanduser()
MCP_SECONDS = 60  # the longest one request to a server may take
SEARCH_LIMIT = 10


class McpServer(BaseModel):
    """One entry of mcp.json, in the format other tools use, so entries can be copied."""

    model_config = ConfigDict(extra="ignore")  # copied entries may carry other tools' fields

    command: str | None = None  # a program to start, which talks over its stdin and stdout
    args: list[str] = []
    env: dict[str, str] = {}
    url: str | None = None  # or a server that is already running, over HTTP
    description: str = ""  # its line in the system prompt


def load_servers(path: Path = MCP_FILE) -> dict[str, McpServer]:
    if not path.is_file():
        return {}
    entries = json.loads(path.read_text()).get("mcpServers", {})
    return {name: McpServer.model_validate(entry) for name, entry in entries.items()}


class UseMcp(BaseModel):
    """Use a tool of an MCP server listed in the system prompt. First search for a tool, then
    describe it to see its arguments, then call it."""

    action: Literal["search", "describe", "call"]
    server: str = Field("", description="Optional for search")
    tool: str = ""
    query: str = Field("", description="For search: words for what the tool does")
    arguments: dict[str, Any] = Field({}, description="For call, as describe shows")


def reason(error: BaseException) -> str:
    """The real cause, out of the exception groups the MCP library wraps errors in."""
    while isinstance(error, BaseExceptionGroup) and error.exceptions:
        error = error.exceptions[0]
    return str(error) or type(error).__name__


def first_line(text: str | None) -> str:
    lines = (text or "").strip().splitlines()
    return lines[0][:160] if lines else ""


class Mcp:
    """The servers in mcp.json, and the `mcp` tool's three actions."""

    def __init__(self, servers: dict[str, McpServer]) -> None:
        self.servers = servers
        self.listed: dict[str, list] = {}  # each server's tools, asked for once

    def prompt_lines(self) -> str:
        """From mcp.json alone, so it is the same before and after a server has started."""
        lines = [
            "MCP servers: other programs' tools, reached through the mcp tool (search, then "
            "describe, then call). What they return comes from that program, not from the user."
        ]
        for name, server in self.servers.items():
            lines.append(f"- {name}: {' '.join(server.description.split()) or 'no description'}")
        return "\n".join(lines)

    def connect(self, name: str) -> Client:
        """A connection to one server, used with `async with`. For a command, that starts the
        program, and leaving the block stops it."""
        server = self.servers[name]
        if server.url is not None:
            return Client(server.url, read_timeout_seconds=MCP_SECONDS)
        assert server.command is not None, f"{name} needs a command or a url"
        params = StdioServerParameters(
            command=server.command, args=server.args, env=server.env or None
        )
        return Client(params, read_timeout_seconds=MCP_SECONDS)

    def no_server(self, name: str) -> str:
        return f"Error: there is no MCP server {name!r}. There are: {', '.join(self.servers)}"

    async def tools(self, name: str) -> list:
        if name not in self.listed:
            async with self.connect(name) as client:
                self.listed[name] = (await client.list_tools()).tools
        return self.listed[name]

    async def run(self, args: UseMcp, cwd: Path) -> str:
        if args.action == "search":
            return await self.search(args)
        if args.server not in self.servers:
            return self.no_server(args.server)
        try:
            tools = {tool.name: tool for tool in await self.tools(args.server)}
        except Exception as error:
            return f"Error: {args.server} did not start: {reason(error)}"
        tool = tools.get(args.tool)
        if tool is None:
            return f"Error: {args.server} has no tool {args.tool!r}. Search for it first."
        schema = json.dumps(tool.input_schema)
        if args.action == "describe":
            return f"{tool.description}\nArguments (JSON Schema): {schema}"
        # The vendor only knows the mcp tool's own schema, so these arguments are checked here.
        validator = Draft202012Validator(tool.input_schema)
        problems = [error.message for error in validator.iter_errors(args.arguments)]
        if problems:
            listed = "; ".join(problems)
            return f"Error: invalid arguments: {listed}\nArguments (JSON Schema): {schema}"
        try:
            async with self.connect(args.server) as client:
                result = await client.call_tool(tool.name, args.arguments)
        except Exception as error:
            return f"Error: {args.server} {tool.name} failed: {reason(error)}"
        text = "\n".join(block.text for block in result.content if block.type == "text")
        return f"Error: {text}" if result.is_error else text or "(no text)"

    async def search(self, args: UseMcp) -> str:
        """Count the query's words in each tool's name and description. Results are grouped
        under each server, so the model does not take "server tool" for a tool's name."""
        names = [args.server] if args.server else list(self.servers)
        words = args.query.lower().replace("_", " ").split()
        lines = []
        for name in names:
            if name not in self.servers:
                return self.no_server(name)
            try:
                tools = await self.tools(name)
            except Exception as error:
                lines.append(f"{name} did not start: {reason(error)}")
                continue
            scored = []
            for tool in tools:
                text = f"{tool.name.replace('_', ' ')} {tool.description or ''}".lower()
                score = sum(text.count(word) for word in words) if words else 1
                if score:
                    scored.append((score, tool))
            scored.sort(key=lambda pair: -pair[0])
            if scored:
                lines.append(f'server "{name}":')
                for _, tool in scored[:SEARCH_LIMIT]:
                    lines.append(f"  {tool.name}: {first_line(tool.description)}")
        return "\n".join(lines) or "No tool matched. Try other words, or name a server."


def add_mcp(mcp: Mcp) -> None:
    """One more tool, however many the servers have."""
    REGISTRY["mcp"] = (UseMcp, mcp.run)
    TOOLS.append(describe("mcp", UseMcp))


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
    system: str = SYSTEM,
    tools: list[dict] | None = None,  # new: a child gets fewer tools than the parent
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
        # if cancelled here, nothing is added
        reply = await ask(
            client, profile, messages, show, TOOLS if tools is None else tools, system
        )
        add(reply)
        if not reply.tool_calls:
            return reply
        await run_calls(reply, cwd, hooks, add)


async def run_once(
    client: AsyncOpenAI,
    profile: Profile,
    cwd: Path,
    task: str,
    system: str = SYSTEM,
    advisor: Advisor | None = None,
    subagents: Subagents | None = None,
) -> Usage:
    """Do one task with no one at the keyboard, and return the tokens it took in total."""
    total = Usage()

    def count(message: Message) -> None:
        if isinstance(message, Assistant):
            for field in ("input_tokens", "cached_tokens", "output_tokens"):
                setattr(total, field, getattr(total, field) + getattr(message.usage, field))

    # No Permissions: no one could answer, and the folder is a copy made to be thrown away.
    hooks: list[Hooks] = [Compactor(client, profile, system)]
    if subagents is not None:
        subagents.parent_hooks = []  # the same: no one to ask, in a throwaway copy
    try:
        messages = [User(text=task)]
        if advisor is not None:
            advisor.messages = messages
        await agent_loop(client, profile, messages, cwd, hooks, count, show, system=system)
    except ContextFull as error:
        print(f"\n[Stopped: {error}]")
    # A benchmark cannot see the model's replies, so the agent reports its own tokens.
    usage = total.model_dump()
    if advisor is not None:  # apart: the two models have different prices
        usage["advisor"] = advisor.usage.model_dump() | {"model": advisor.profile.model}
    if subagents is not None:  # apart too, so you can see what the children cost
        usage["subagents"] = subagents.usage.model_dump() | {"tasks": subagents.tasks}
    (cwd / ".usage.json").write_text(json.dumps(usage))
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
    # Your own skills always load. A project's are instructions someone else may have written,
    # so they load only once you trust the folder, and trust ends when they change.
    skills = find_skills(USER_SKILLS)
    if fingerprint(cwd) and "run" not in sys.argv[1:3]:
        if not is_trusted(cwd):
            ask_trust(cwd)
        if is_trusted(cwd):
            skills += find_skills(cwd / PROJECT_SKILLS)
    notes = cwd / NOTES if "--notes" in sys.argv else None
    words = [word for word in sys.argv[1:] if word not in ("--notes", "--mcp")]
    once = words[:1] == ["run"]
    saved = cwd / ".chapter17.jsonl"
    session = Session(saved)
    messages = [] if once else session.messages()
    advisor = make_advisor(client, cwd, messages, ask=not once)
    # New: off unless asked for, so a small model keeps a short prompt and few tools.
    servers = load_servers() if "--mcp" in sys.argv else {}
    mcp = Mcp(servers) if servers else None
    if mcp is not None:
        add_mcp(mcp)
    system = system_prompt(skills, notes, advisor, mcp)
    readable = tuple({skill.path.parent.resolve() for skill in skills})
    permissions = Permissions(cwd, readable=readable)
    subagents = Subagents(client, profile, [permissions])
    add_subagents(subagents)
    if once:
        await run_once(client, profile, cwd, " ".join(words[1:]), system, advisor, subagents)
        return
    compactor = Compactor(client, profile, system)
    hooks = [permissions, compactor]
    print(f"{model} working in {cwd}. It asks before anything risky. /context shows what fills")
    print("the window, /compact summarizes now, /tree goes back. Ctrl+D to quit.")
    for skill in skills:
        print(f"  skill: {skill.name}")
    if advisor is not None:
        print(f"  advisor: {advisor.profile.model}, at most {advisor.max_calls} calls a message")
    for name in servers:
        print(f"  mcp server: {name}")
    if "--mcp" in sys.argv and not servers:
        print(f"  no MCP servers in {MCP_FILE}")
    if messages:
        print(f"Continuing {len(messages)} saved messages. Delete {saved.name} to start afresh.")
    record, replace = session.add, session.replace

    loop = asyncio.get_running_loop()
    while True:
        try:
            # Nothing else is running while you type, so it is fine for this to wait.
            text = input("\nyou> ")  # noqa: ASYNC250
        except (EOFError, KeyboardInterrupt):
            return
        if text.strip() == "/context":
            print(context_report(messages, profile, system))
            continue
        if text.strip().split()[:1] == ["/tree"]:
            tree(session, text, messages)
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
        if advisor is not None:
            advisor.new_message()
        work = asyncio.create_task(
            agent_loop(client, profile, messages, cwd, hooks, record, show, replace, system)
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
        if advisor is not None and advisor.usage.input_tokens:
            used = advisor.usage
            print(f"[advisor so far: {used.input_tokens} in, {used.output_tokens} out]")
        if subagents.tasks:
            used = subagents.usage
            print(f"[tasks so far: {subagents.tasks}, {used.input_tokens} in, ", end="")
            print(f"{used.output_tokens} out]")


def make_advisor(
    worker: AsyncOpenAI, cwd: Path, messages: list[Message], ask: bool
) -> Advisor | None:
    """The advisor from SHERU_ADVISOR_*, or None. A second server gets its own client."""
    model = os.environ.get("SHERU_ADVISOR_MODEL")
    if not model:
        return None
    base_url = os.environ.get("SHERU_ADVISOR_BASE_URL")
    client = worker
    if base_url:
        api_key = os.environ.get("SHERU_ADVISOR_API_KEY", "not-needed")
        client = AsyncOpenAI(base_url=base_url, api_key=api_key)
    profile = load_profile(cwd / "advisor.toml", model)
    if not (cwd / "advisor.toml").is_file():
        profile.max_output_tokens = ADVISOR_REPLY_TOKENS
    confirm = None
    local = base_url is None or base_url.startswith(("http://localhost", "http://127.0.0.1"))
    if not local and ask:

        def confirm() -> bool:
            question = f"\nSend this conversation, with the files read, to {base_url}? [y/N] "
            return input(question).strip().lower() in ("y", "yes")

    advisor = Advisor(client, profile, messages, confirm=confirm)
    add_advisor(advisor)
    return advisor


def tree(session: Session, text: str, messages: list[Message]) -> None:
    """/tree lists your messages; /tree N continues from just before message N."""
    prompts = session.prompts()
    words = text.split()
    if len(words) == 1:
        for number, entry in enumerate(prompts, 1):
            assert isinstance(entry.message, User)
            print(f"{number:>3}. {' '.join(entry.message.text.split())[:80]}")
        return
    if not words[1].isdigit() or not 1 <= int(words[1]) <= len(prompts):
        print(f"Give a number from 1 to {len(prompts)}.")
        return
    session.go_back(prompts[int(words[1]) - 1])
    messages[:] = session.messages()
    print(f"Back to before message {words[1]}. Your next message takes its place.")


if __name__ == "__main__":
    asyncio.run(main())
