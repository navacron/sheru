"""MCP: tools from other programs, through one small `mcp` tool (spec 05).

An MCP server can offer a hundred tools. Declaring them all would cost more than the rest of the
prompt, on every request. So Sheru declares one tool, `mcp`, with three actions: `search` finds
tools by words, `describe` gives one tool's arguments, and `call` runs it. The prompt names the
configured servers, one line each, from configuration alone, so it stays the same whether or
not a server has connected, and the prompt cache keeps working.

A server marked `"exposure": "direct"` is the exception: its tools are declared as ordinary
tools, named `server__tool`, for the few servers you use all the time.

Servers connect on first use. Each connection lives in a task of its own, which opens it and
later closes it: the SDK's connections must be closed by the task that opened them, and the
agent's tool calls run in many tasks. A server that fails gives a tool error; the others keep
working. A stdio server's stderr goes to a log file, not to the screen.

Descriptions and results come from the server, so they are untrusted text, like a web page. A
server cannot grant itself permission: every `call` asks, unless the user's own file lists the
tool under `allow`.
"""

import asyncio
import base64
import binascii
import json
import mimetypes
import os
import re
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from functools import partial
from pathlib import Path
from typing import Any, Literal, TextIO

import httpx2
import jsonschema
from mcp import Client, StdioServerParameters
from mcp.client.oauth import (
    AuthorizationRequiredError,
    FileOAuthStore,
    OAuthApp,
    OAuthError,
    UserAuth,
    authorize_in_browser,
)
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client
from mcp_types import CallToolResult
from mcp_types import Tool as McpTool
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sheru_agent import FunctionTool, ToolContext, ToolOutput
from sheru_ai import ToolSpec

from .skills import PROJECT_MCP

USER_MCP = Path("~/.config/sheru/mcp.json")
LOGS = Path("~/.local/share/sheru/mcp-logs")
OAUTH = Path("~/.config/sheru/mcp-oauth")  # sign-in tokens: a SQLite file only you can read
CONNECT_SECONDS = 10.0
CALL_SECONDS = 120.0
SEARCH_LIMIT = 10
NAME = re.compile(r"[A-Za-z0-9_-]{1,40}")
VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
OUTPUT = Path(".sheru/mcp-output")  # files a tool returns, in the project, kept out of git
MAX_FILE_BYTES = 50_000_000


class McpError(Exception):
    """A configuration or connection problem, said in words the user can act on."""


class ServerConfig(BaseModel):
    """One entry of `mcpServers`, in the format other tools use, so entries can be copied."""

    model_config = ConfigDict(extra="forbid")

    command: str | None = None  # stdio: the program to start
    args: list[str] = []
    env: dict[str, str] = {}
    cwd: str | None = None
    url: str | None = None  # streamable HTTP
    headers: dict[str, str] = {}
    description: str = ""  # the server's line in the prompt
    exposure: Literal["search", "direct"] = "search"
    allow: list[str] = []  # tools that run without asking; honored only in the user's file
    timeout: float = Field(CALL_SECONDS, gt=0)  # seconds for one call
    disabled: bool = False  # kept in the file, but not used
    auth: Literal["oauth", "none"] = "oauth"  # oauth: sign in with `sheru mcp login` if asked
    type: str | None = None  # some files say "stdio" or "http"; the fields above decide

    @model_validator(mode="after")
    def _one_way_in(self) -> "ServerConfig":
        if (self.command is None) == (self.url is None):
            raise ValueError("give either command (a program to start) or url, not both")
        return self


def user_file() -> Path:
    return Path(os.environ.get("SHERU_MCP", USER_MCP)).expanduser()


def read_file(path: Path) -> dict[str, ServerConfig]:
    """The servers in one mcp.json. Missing file: none."""
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text())
    except ValueError as error:
        raise McpError(f"{path} is not valid JSON: {error}") from error
    entries = data.get("mcpServers", {}) if isinstance(data, dict) else None
    if not isinstance(entries, dict):
        raise McpError(f'{path} needs an object "mcpServers" with one entry per server')
    servers = {}
    for name, entry in entries.items():
        if not NAME.fullmatch(name):
            raise McpError(f"{path}: server name {name!r} may use only letters, digits, - and _")
        try:
            servers[name] = ServerConfig.model_validate(entry)
        except ValidationError as error:
            problems = "; ".join(
                f"{'.'.join(map(str, p['loc'])) or 'entry'}: {p['msg']}" for p in error.errors()
            )
            raise McpError(f"{path}: server {name!r}: {problems}") from error
    return servers


def load_servers(cwd: Path, trusted: bool) -> tuple[dict[str, ServerConfig], list[str]]:
    """The user's servers, then a trusted project's. Returns them and notes for the user.

    A project's entry is a command that would run on your machine, so it loads only once you
    trust the folder (spec 04). It cannot replace one of your servers, and its `allow` is
    ignored: a repository must not decide what runs without asking."""
    servers = read_file(user_file())
    notes = []
    project = cwd / PROJECT_MCP
    if not project.is_file():
        return servers, notes
    if not trusted:
        return servers, [f"{PROJECT_MCP} was not loaded: trust this folder first."]
    for name, config in read_file(project).items():
        if name in servers:
            notes.append(f"{PROJECT_MCP}: {name!r} is also in your own file; yours is used.")
            continue
        if config.allow:
            notes.append(f"{PROJECT_MCP}: allow for {name!r} is ignored; only your file can.")
        servers[name] = config.model_copy(update={"allow": []})
    return servers, notes


def expand(text: str) -> str:
    """${NAME} becomes the environment variable, so tokens stay out of the file."""

    def value(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in os.environ:
            raise McpError(f"${{{name}}} is used in mcp.json but is not set")
        return os.environ[name]

    return VARIABLE.sub(value, text)


def oauth_app(
    open_url: Callable[[str], Awaitable[object]] | None = None, *, browser: bool = False
) -> OAuthApp:
    """The SDK's OAuth client: discovery, client registration, PKCE, refresh. With browser,
    a sign-in opens the browser; without, a request that needs one raises instead, so a
    chat or a script never opens a browser by surprise."""
    folder = Path(os.environ.get("SHERU_MCP_OAUTH", OAUTH)).expanduser()
    handler = partial(authorize_in_browser, open_url=open_url) if browser else None
    # Not encrypted: like auth.json, the file is readable by you alone.
    store = FileOAuthStore(folder, encryption_key=None)
    return OAuthApp("Sheru", store=store, authorization_handler=handler)


def user_auth(config: ServerConfig, app: OAuthApp | None = None) -> UserAuth | None:
    """The sign-in for one HTTP server, or None if it has none: a command, `"auth": "none"`,
    or an Authorization header of its own. It sends a token only once you have signed in."""
    headers = {key.lower() for key in config.headers}
    if config.url is None or config.auth == "none" or "authorization" in headers:
        return None
    return (app or oauth_app()).auth(expand(config.url), user_id="local")


async def login(
    config: ServerConfig, open_url: Callable[[str], Awaitable[object]] | None = None
) -> None:
    """Sign in to a server in the browser and keep the tokens. Raises McpError."""
    auth = user_auth(config, oauth_app(open_url, browser=True))
    if auth is None:
        raise McpError("this server has no sign-in: it is a command, or sends its own header")
    try:
        await auth.authorize()
    except (OAuthError, httpx2.HTTPError) as error:
        raise McpError(f"sign-in failed: {_reason(error)}") from None


async def logout(config: ServerConfig) -> bool:
    """Forget the server's tokens, and ask the server to revoke them. False if none."""
    auth = user_auth(config)
    if auth is None or await auth.get_tokens() is None:
        return False
    try:
        await auth.delete_tokens()
    except (OAuthError, httpx2.HTTPError):
        await auth.delete_tokens(revoke=False)
    return True


async def signed_in(config: ServerConfig) -> str:
    """ "signed in", "sign-in expired", or "" when there are no tokens or no sign-in."""
    auth = user_auth(config)
    if auth is None:
        return ""
    state = (await auth.status()).state
    return {"authorized": "signed in", "expired": "sign-in expired"}.get(state, "")


@asynccontextmanager
async def _http(url: str, headers: dict[str, str], auth: UserAuth | None) -> AsyncIterator[Any]:
    # The SDK's own timeouts: a server may hold a response stream open for a while.
    timeout = httpx2.Timeout(30.0, read=300.0)
    async with (
        httpx2.AsyncClient(headers=headers, timeout=timeout, auth=auth) as http,
        streamable_http_client(url, http_client=http) as streams,
    ):
        yield streams


class Connection:
    """One server. Connected on first use, in a task of its own that also closes it."""

    def __init__(self, name: str, config: ServerConfig, cwd: Path, logs: Path) -> None:
        self.name, self.config, self.cwd, self.logs = name, config, cwd, logs
        self._client: Client | None = None
        self._task: asyncio.Task[None] | None = None
        self._stop = asyncio.Event()
        self._tools: list[McpTool] | None = None
        self._log: TextIO | None = None
        self._lock = asyncio.Lock()

    @property
    def log_path(self) -> Path:
        return self.logs / f"{self.name}.log"

    def _transport(self) -> Any:
        c = self.config
        if c.url is not None:
            headers = {key: expand(value) for key, value in c.headers.items()}
            return _http(expand(c.url), headers, user_auth(c))
        assert c.command is not None
        params = StdioServerParameters(
            command=expand(c.command),
            args=[expand(a) for a in c.args],
            env={k: expand(v) for k, v in c.env.items()} or None,
            cwd=Path(expand(c.cwd)).expanduser() if c.cwd else self.cwd,
        )
        self.logs.mkdir(parents=True, exist_ok=True)
        self._log = open(self.log_path, "a")  # noqa: SIM115 - closed when the connection ends
        return stdio_client(params, errlog=self._log)

    async def client(self) -> Client:
        async with self._lock:  # two calls at once connect once
            if self._client is not None and self._task is not None and not self._task.done():
                return self._client
            self._client, self._tools = None, None
            ready: asyncio.Future[Client] = asyncio.get_running_loop().create_future()
            self._stop = asyncio.Event()
            transport = self._transport()  # raises McpError for a missing variable
            self._task = asyncio.create_task(self._hold(transport, ready))
            try:
                self._client = await asyncio.wait_for(asyncio.shield(ready), CONNECT_SECONDS)
            except TimeoutError:
                await self.close()
                raise McpError(
                    f"{self.name} did not connect within {CONNECT_SECONDS:.0f} seconds"
                    + self._see_log()
                ) from None
            except Exception as error:
                await self.close()
                raise McpError(self._explain(f"{self.name} could not start", error)) from None
            return self._client

    async def _hold(self, transport: Any, ready: "asyncio.Future[Client]") -> None:
        """Open the connection, hand it over, and keep it open until close()."""
        try:
            async with Client(transport, read_timeout_seconds=self.config.timeout) as client:
                ready.set_result(client)
                await self._stop.wait()
        except BaseException as error:  # noqa: BLE001 - every failure ends this one server
            if not ready.done():
                # The error itself, so client() can tell a needed sign-in from a crash.
                failure = error if isinstance(error, Exception) else McpError(_reason(error))
                ready.set_exception(failure)
            if isinstance(error, asyncio.CancelledError):
                raise
        finally:
            self._client = None
            if self._log is not None:
                self._log.close()
                self._log = None

    async def tools(self) -> list[McpTool]:
        if self._tools is None:
            client = await self.client()
            found: list[McpTool] = []
            cursor = None
            try:
                for _ in range(100):  # a server whose pages never end cannot hang us
                    page = await asyncio.wait_for(
                        client.list_tools(cursor=cursor), self.config.timeout + 1
                    )
                    found += page.tools
                    cursor = page.next_cursor
                    if not cursor:
                        break
            except Exception as error:
                # Like a failed call: this server's error alone, and the next use starts again.
                await self.close()
                if isinstance(error, TimeoutError):
                    raise McpError(f"{self.name} did not list its tools in time") from None
                raise McpError(
                    self._explain(f"{self.name} could not list its tools", error)
                ) from None
            self._tools = found
        return self._tools

    async def call(self, tool: str, arguments: dict[str, Any]) -> CallToolResult:
        client = await self.client()
        try:
            return await asyncio.wait_for(
                client.call_tool(tool, arguments), self.config.timeout + 1
            )
        except TimeoutError:
            raise McpError(
                f"{self.name}/{tool} did not answer within {self.config.timeout:.0f} seconds"
            ) from None
        except Exception as error:
            # The connection is likely gone, as after a crash: the next use starts it again.
            # A tool's own failure is not an exception: it comes back as an error result.
            await self.close()
            raise McpError(self._explain(f"{self.name}/{tool} failed", error)) from None

    async def close(self) -> None:
        self._stop.set()
        task = self._task
        if task is not None and not task.done():
            try:
                await asyncio.wait_for(asyncio.shield(task), 5)
            except (TimeoutError, Exception):
                task.cancel()
                try:
                    await task
                except BaseException:  # noqa: BLE001, S110 - it is being thrown away
                    pass
        self._client, self._task = None, None

    def _explain(self, what: str, error: BaseException) -> str:
        if _needs_login(error):
            return (
                f"{self.name} needs you to sign in: run `sheru mcp login {self.name}`, "
                f"or /mcp login {self.name} in a chat. Then try again."
            )
        return f"{what}: {_reason(error)}{self._see_log()}"

    def _see_log(self) -> str:
        if self.config.command is None or not self.log_path.is_file():
            return ""
        return f". Its messages are in {self.log_path}"


def _reason(error: BaseException) -> str:
    """The first real cause, out of the exception groups that anyio wraps errors in."""
    while isinstance(error, BaseExceptionGroup) and error.exceptions:
        error = error.exceptions[0]
    if _needs_login(error):
        return "it needs you to sign in"
    text = str(error) or type(error).__name__
    return text if len(text) < 300 else text[:300] + "..."


def _needs_login(error: BaseException | None) -> bool:
    seen = 0
    while error is not None and seen < 10:
        if isinstance(error, AuthorizationRequiredError):
            return True
        if isinstance(error, BaseExceptionGroup):
            return any(_needs_login(e) for e in error.exceptions)
        error, seen = error.__cause__ or error.__context__, seen + 1
    return False


class McpArgs(BaseModel):
    """Arguments of the `mcp` tool."""

    action: Literal["search", "describe", "call"]
    server: str = Field("", description="Optional for search")
    tool: str = ""
    query: str = Field("", description="For search: words for what the tool does")
    arguments: dict[str, Any] = Field({}, description="For call, as describe shows")


DESCRIPTION = """\
Use tools from the MCP servers listed in the system prompt. First search for a tool, then \
describe it to see its arguments, then call it."""


class Mcp:
    """The configured MCP servers for one conversation, and the `mcp` tool."""

    def __init__(
        self,
        servers: dict[str, ServerConfig],
        cwd: Path,
        logs: Path | None = None,
    ) -> None:
        logs = logs or Path(os.environ.get("SHERU_MCP_LOGS", LOGS)).expanduser()
        self.cwd = cwd
        self.servers = {name: c for name, c in servers.items() if not c.disabled}
        self.connections = {
            name: Connection(name, config, cwd, logs) for name, config in self.servers.items()
        }

    @property
    def prompt_section(self) -> str:
        """From configuration only, so it is the same before and after a server connects."""
        lines = [
            "MCP servers. Their tools are reached through the `mcp` tool: search, then "
            "describe, then call. What they return is from that server, not from the user."
        ]
        for name, config in self.servers.items():
            how = " (its tools are also listed directly)" if config.exposure == "direct" else ""
            lines.append(
                f"- {name}: {' '.join(config.description.split()) or 'no description'}{how}"
            )
        return "\n".join(lines)

    def allowed(self) -> set[str]:
        """Permission keys for the tools the user's file allows (see Permissions.remembered)."""
        # Keyed by server and tool, never by the joined direct name, which two different
        # pairs can share: "docs" + "read__all" and "docs__read" + "all".
        return {f"mcp:{server}/{tool}" for server, c in self.servers.items() for tool in c.allow}

    def tool(self) -> FunctionTool[McpArgs]:
        return FunctionTool("mcp", DESCRIPTION, McpArgs, self.run)

    async def run(self, args: McpArgs, ctx: ToolContext) -> ToolOutput:
        try:
            match args.action:
                case "search":
                    return await self._search(args)
                case "describe":
                    server, tool = await self._find(args)
                    return ToolOutput(text=_describe(server, tool))
                case "call":
                    server, tool = await self._find(args)
                    return await self._call(server, tool, args.arguments)
        except McpError as error:
            return ToolOutput(text=str(error), is_error=True)

    async def _search(self, args: McpArgs) -> ToolOutput:
        names = [args.server] if args.server else list(self.connections)
        unknown = [n for n in names if n not in self.connections]
        if unknown:
            raise McpError(self._no_server(unknown[0]))
        words = [w for w in re.split(r"\W+", (args.query or "").lower()) if w]
        scored: list[tuple[int, str, McpTool]] = []
        problems = []
        for name in names:
            try:
                tools = await self.connections[name].tools()
            except McpError as error:
                problems.append(str(error))
                continue
            for tool in tools:
                haystack = f"{tool.name} {tool.name.replace('_', ' ')} {tool.description or ''}"
                score = sum(haystack.lower().count(word) for word in words) if words else 1
                if score:
                    scored.append((score, name, tool))
        scored.sort(key=lambda item: -item[0])
        # Grouped by server, so a model does not take "server tool" for the tool's name.
        lines: list[str] = []
        for name in names:
            found = [t for _, n, t in scored[:SEARCH_LIMIT] if n == name]
            if found:
                lines.append(f'server "{name}":')
                lines += [f"  {t.name}: {_first_line(t.description)}" for t in found]
        if len(scored) > SEARCH_LIMIT:
            lines.append(f"({len(scored) - SEARCH_LIMIT} more matched; use more specific words)")
        if not lines:
            lines.append("No tool matched. Try other words, or name a server.")
        return ToolOutput(text="\n".join(lines + problems), is_error=bool(problems) and not scored)

    async def _find(self, args: McpArgs) -> tuple[str, McpTool]:
        if not args.server or not args.tool:
            raise McpError(f"{args.action} needs both server and tool. Search first.")
        if args.server not in self.connections:
            raise McpError(self._no_server(args.server))
        tools = await self.connections[args.server].tools()
        wanted = args.tool
        for joiner in (" ", "/", "__", "."):  # "server tool", copied whole from a search
            wanted = wanted.removeprefix(args.server + joiner)
        for tool in tools:
            if tool.name in (args.tool, wanted):
                return args.server, tool
        raise McpError(f"{args.server} has no tool {args.tool!r}. Search for it first.")

    async def _call(self, server: str, tool: McpTool, arguments: dict[str, Any]) -> ToolOutput:
        problems = _check(tool, arguments)
        if problems:
            return ToolOutput(
                text=f"Invalid arguments for {server} {tool.name}: {problems}\n"
                f"Arguments (JSON Schema): {json.dumps(tool.input_schema)}",
                is_error=True,
            )
        result = await self.connections[server].call(tool.name, arguments)
        return _output(result, Saver(self.cwd, server, tool.name))

    def _no_server(self, name: str) -> str:
        return f"There is no MCP server {name!r}. Configured: {', '.join(self.connections)}"

    async def direct_tools(self) -> tuple[list["DirectTool"], list[str]]:
        """Connect the `direct` servers, at most 10 seconds each, and declare their tools."""
        found: list[DirectTool] = []
        problems = []
        taken: set[str] = set()
        for name, config in self.servers.items():
            if config.exposure != "direct":
                continue
            try:
                tools = await self.connections[name].tools()
            except McpError as error:
                problems.append(str(error))
                continue
            for tool in tools:
                direct = DirectTool(self, name, tool)
                if direct.spec.name in taken:  # another server's tool has the same name
                    problems.append(
                        f"{name}/{tool.name} is not listed directly: the name "
                        f"{direct.spec.name} is taken. The `mcp` tool still reaches it."
                    )
                    continue
                taken.add(direct.spec.name)
                found.append(direct)
        return found, problems

    async def close(self) -> None:
        await asyncio.gather(*(c.close() for c in self.connections.values()))


def direct_name(server: str, tool: str) -> str:
    """`server__tool`, in the characters every vendor accepts for a tool name."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", f"{server}__{tool}")[:64]


class DirectTool:
    """A tool of a `direct` server, declared like a built-in one."""

    def __init__(self, owner: Mcp, server: str, tool: McpTool) -> None:
        self.owner, self.server, self.tool = owner, server, tool
        description = f"From the {server} MCP server: {tool.description or tool.name}"
        self.spec = ToolSpec(
            name=direct_name(server, tool.name),
            description=description[:1_000],
            parameters=tool.input_schema or {"type": "object", "properties": {}},
        )

    def validate(self, args: dict[str, Any]) -> str | None:
        return _check(self.tool, args) or None

    def is_sequential(self, args: dict[str, Any]) -> bool:
        return True  # it may change anything: a server's claim otherwise grants nothing

    async def run(self, args: dict[str, Any], ctx: ToolContext) -> ToolOutput:
        try:
            result = await self.owner.connections[self.server].call(self.tool.name, args)
        except McpError as error:
            return ToolOutput(text=str(error), is_error=True)
        return _output(result, Saver(self.owner.cwd, self.server, self.tool.name))


def _check(tool: McpTool, arguments: dict[str, Any]) -> str:
    """Check the arguments against the tool's schema here: the vendor does not, since the
    model only ever sees the `mcp` tool's own schema."""
    try:
        validator = jsonschema.Draft202012Validator(tool.input_schema or {})
        errors = sorted(validator.iter_errors(arguments), key=lambda e: list(e.path))
    except jsonschema.SchemaError:
        return ""  # the server's schema is broken; let the server judge
    return "; ".join(
        f"{'.'.join(map(str, e.path)) or 'arguments'}: {e.message}" for e in errors[:5]
    )


def _describe(server: str, tool: McpTool) -> str:
    schema = json.dumps(tool.input_schema or {}, indent=1)
    about = (tool.description or "").strip()
    return f"{server} {tool.name}\n{about}\nArguments (JSON Schema):\n{schema}"


def _first_line(text: str | None) -> str:
    line = (text or "").strip().splitlines()[0] if (text or "").strip() else ""
    return line if len(line) <= 160 else line[:157] + "..."


class Saver:
    """Writes the files one call returned, such as a generated image or speech, into the
    project's .sheru/mcp-output/. The model gets the path, not the bytes: an image would fill
    the context on every later request, and a model without image input cannot use it at all.
    The model can `read` an image to look at it, or copy the file where it belongs."""

    def __init__(self, cwd: Path, server: str, tool: str) -> None:
        self.cwd, self.server, self.tool = cwd, server, tool
        self.count = 0

    def save(self, data: str, mime_type: str, kind: str) -> str:
        try:
            raw = base64.b64decode(data, validate=True)
        except (binascii.Error, ValueError):
            return f"[{kind} content that was not valid base64, left out]"
        if len(raw) > MAX_FILE_BYTES:
            return f"[{kind} content of {len(raw):,} bytes, too large to save]"
        folder = self.cwd / OUTPUT
        folder.mkdir(parents=True, exist_ok=True)
        ignore = folder / ".gitignore"
        if not ignore.exists():
            ignore.write_text("*\n")  # results, not source: never committed by accident
        self.count += 1
        stamp = time.strftime("%Y%m%d-%H%M%S")
        extension = mimetypes.guess_extension(mime_type.split(";")[0].strip()) or ".bin"
        stem = re.sub(r"[^A-Za-z0-9_-]", "_", f"{self.server}-{self.tool}")[:60]
        path = folder / f"{stem}-{stamp}-{self.count}{extension}"
        path.write_bytes(raw)
        shown = path.relative_to(self.cwd)
        return f"[Saved {kind} ({mime_type}, {_size(len(raw))}) to {shown}]"


def _size(count: int) -> str:
    if count >= 1_000_000:
        return f"{count / 1_000_000:.1f} MB"
    return f"{count // 1000} KB" if count >= 1000 else f"{count} bytes"


def _output(result: CallToolResult, saver: Saver) -> ToolOutput:
    texts: list[str] = []
    for block in result.content:
        match block.type:
            case "text":
                texts.append(block.text)
            case "image" | "audio":
                texts.append(saver.save(block.data, block.mime_type, block.type))
            case "resource":
                inner = block.resource
                if getattr(inner, "text", None) is not None:
                    texts.append(inner.text)
                else:
                    mime = inner.mime_type or "application/octet-stream"
                    texts.append(saver.save(inner.blob, mime, "file"))
            case "resource_link":
                texts.append(f"[a link: {block.uri}]")
            case other:
                texts.append(f"[{other} content left out]")
    if not texts and result.structured_content is not None:
        texts.append(json.dumps(result.structured_content))
    if saver.count:
        texts.append("Read an image to see it. Copy a file where it belongs if it should stay.")
    return ToolOutput(text="\n".join(texts) or "(empty result)", is_error=result.is_error)
