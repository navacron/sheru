"""The `sheru` command."""

import asyncio
import json
import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Annotated, Any

import typer
from rich.console import Console
from rich.text import Text
from sheru_agent import MAX_TURNS, AgentEnd, AgentEvent, MessageAdded, TurnEnd
from sheru_ai import (
    AssistantMessage,
    ImageBlock,
    OpenAICompatProvider,
    ProviderError,
    Usage,
    UserMessage,
)
from sheru_coding import (
    Advisor,
    AdvisorChoice,
    CodingAgent,
    Mcp,
    McpError,
    ServerConfig,
    Subagents,
    is_trusted,
    load_servers,
    trust,
)
from sheru_coding.mcp import login as mcp_login
from sheru_coding.mcp import logout as mcp_logout
from sheru_coding.mcp import signed_in as mcp_signed_in
from sheru_coding.permissions import Mode
from sheru_coding.sessions import MESSAGE, Recorder, SessionStore
from sheru_coding.skills import fingerprint

from . import attach, catalog, first_run, share, templates, thinking
from . import auth as keys
from . import doctor as doctor_checks
from .config import (
    AdvisorSettings,
    ConfigError,
    Resolved,
    advisor_settings,
    load_file,
    provider_settings,
    resolve,
    with_model,
    with_project,
)
from .editing import HISTORY, Editing
from .lines import LineReader, Queued
from .render import ChatDisplay, Totals, banner, clean, stderr_console
from .signin import SignInError, sign_in_openrouter

EXIT_CODES = {"done": 0, "error": 1, "length": 3, "max_turns": 3, "cancelled": 130}
SUBCOMMANDS = {"doctor", "models", "sessions", "auth", "mcp"}
HELP = """\
/help     show this
/paste    attach the clipboard's image to your next message
/usage    tokens and cost so far
/new      start a new session; the old one stays saved
/resume   list this folder's recent sessions; /resume ID switches to one
/name     name this session, so lists show it: /name TEXT
/session  this session's id, name, messages and usage
/fork     list your messages; /fork N starts a new session from before message N
/clone    a new session holding a copy of this one
/copy     copy the last answer to the clipboard
/export   write this session to a file: /export notes.md, or /export notes.html
/later    a message sent when the current task finishes: /later TEXT
/tree     list your messages in this session; /tree N continues from before message N
/context  what fills the context window now
/compact  summarize the conversation now; /compact FOCUS says what to keep
/login    add a provider: OpenRouter, Anthropic, OpenAI, or a server at an address
/logout   remove a provider's stored key: /logout NAME
/model    list every model you can reach and switch; /model NAME switches to one directly
/thinking show how much the model thinks; /thinking off or on (local), low, medium, high, default
          /thinking budget N caps thinking in each reply (local), budget off removes it
/advisor  show the advisor and list models to choose it from; /advisor off, on, NAME,
          or remove, which takes it out of your settings
/subagents  show the task tool; /subagents on or off for this session
/mcp        show MCP servers; /mcp on or off; /mcp login NAME, /mcp logout NAME
/todo       show the model's plan; /todo on or off for this session
/permissions  choose what asks first: guarded, ask or full
/quit     exit (or Ctrl+D)
!CMD      run a command yourself; its output goes with your next message. !!CMD keeps it out
To attach an image file, drop it on the terminal, or write its full path or @path.
Up and Down recall earlier messages; Tab completes commands and @paths.
A pasted block is one message; end a line with \\ to go on to the next.
A message typed while Sheru works is sent at its next turn.
Ctrl+C stops the current run. Press it again at an empty prompt to exit."""
COMMANDS = {
    "/help",
    "/paste",
    "/usage",
    "/new",
    "/resume",
    "/name",
    "/session",
    "/fork",
    "/clone",
    "/copy",
    "/export",
    "/later",
    "/thinking",
    "/tree",
    "/context",
    "/compact",
    "/model",
    "/advisor",
    "/login",
    "/logout",
    "/permissions",
    "/setup",
    "/subagents",
    "/mcp",
    "/todo",
    "/quit",
    "/exit",
}

ModelOption = Annotated[
    str | None, typer.Option("--model", "-m", help="provider/name, or a name on the local server")
]

chat_app = typer.Typer(add_completion=False, rich_markup_mode=None)
tools_app = typer.Typer(add_completion=False, rich_markup_mode=None, no_args_is_help=True)
sessions_app = typer.Typer(
    add_completion=False, rich_markup_mode=None, no_args_is_help=True, help="Manage sessions."
)
tools_app.add_typer(sessions_app, name="sessions")
auth_app = typer.Typer(
    add_completion=False, rich_markup_mode=None, no_args_is_help=True, help="Keys for providers"
)
tools_app.add_typer(auth_app, name="auth")
mcp_app = typer.Typer(
    add_completion=False, rich_markup_mode=None, no_args_is_help=True, help="MCP servers"
)
tools_app.add_typer(mcp_app, name="mcp")


def keep_background() -> bool:
    """Ablation 002's switch: background jobs outlive the command that started them."""
    return os.environ.get("SHERU_KEEP_BACKGROUND") == "1"


def skills_on(option: bool) -> bool:
    return option and os.environ.get("SHERU_SKILLS") != "0"


def notes_on(option: bool) -> bool:
    return option or os.environ.get("SHERU_NOTES") == "1"


def subagents_on(option: bool) -> bool:
    """The `task` tool (spec 05): --subagents, SHERU_SUBAGENTS=1, or `subagents = true` in the
    user's config.toml. Off by default until the M6 ablation decides."""
    if option or os.environ.get("SHERU_SUBAGENTS") == "1":
        return True
    try:
        return load_file().get("subagents") is True
    except ConfigError:
        return False


def todo_on(option: bool | None) -> bool:
    """The `todo` checklist tool: --todo, SHERU_TODO=1, or `todo = true` in the user's
    config.toml. Off by default, as ablation 006 decided; --no-todo and SHERU_TODO=0 win."""
    if option is not None:
        return option
    if os.environ.get("SHERU_TODO") in ("0", "1"):
        return os.environ["SHERU_TODO"] == "1"
    try:
        return load_file().get("todo") is True
    except ConfigError:
        return False


def mcp_on(option: bool | None) -> bool:
    """MCP (spec 05): --mcp, SHERU_MCP_ON=1, or `mcp = true` in the user's config.toml.
    Off by default: a small local model does best with few tools and a short prompt.
    --no-mcp wins over the rest."""
    if option is not None:
        return option
    if os.environ.get("SHERU_MCP_ON") == "1":
        return True
    try:
        return load_file().get("mcp") is True
    except ConfigError:
        return False


def mcp_servers(on: bool, trusted: bool) -> Mcp | None:
    """The servers in ~/.config/sheru/mcp.json, and a trusted project's .sheru/mcp.json.
    Nothing starts here: a server starts when the model first uses it. When MCP is off they
    are still read, quietly, so /mcp on can add them later."""
    try:
        servers, notes = load_servers(Path.cwd(), trusted)
    except McpError as error:
        if on:
            stderr_console().print(f"MCP servers not loaded: {error}")
        return None
    if on:
        for note in notes:
            stderr_console().print(note)
    mcp = Mcp(servers, Path.cwd())
    return mcp if mcp.servers else None


def connect_direct(runner: asyncio.Runner, agent: CodingAgent) -> None:
    """Start the servers marked "exposure": "direct", whose tools are declared by name."""
    if not agent.mcp_on:
        return
    for problem in runner.run(agent.connect_mcp()):
        stderr_console().print(f"MCP: {problem}")


def summaries() -> bool:
    """Compaction's summarizing step, on unless SHERU_SUMMARIES=0. For ablations."""
    return os.environ.get("SHERU_SUMMARIES") != "0"


def load_config(trusted: bool) -> dict[str, Any]:
    """The user file, and the project file on top of it in a trusted folder."""
    config = load_file()
    if not trusted:
        return config
    config, refused = with_project(config, Path.cwd())
    if refused:
        stderr_console().print(
            Text(
                f"Ignored in .sheru/config.toml: {', '.join(refused)}. A project file may only "
                "choose and describe models.",
                style="yellow",
            )
        )
    return config


def setup(runner: asyncio.Runner, model: str | None, trusted: bool = False) -> Resolved:
    """Find the model, or exit with code 2 (bad configuration) or 1 (server problem)."""
    try:
        config = load_config(trusted)
        return runner.run(with_model(resolve(model, config), config))
    except ConfigError as error:
        stderr_console().print(Text(f"Configuration: {error}", style="red"))
        raise typer.Exit(2) from error
    except ProviderError as error:
        stderr_console().print(Text(str(error), style="red"))
        raise typer.Exit(1) from error


@chat_app.command(
    epilog="Other commands: sheru doctor (check a model server), sheru models (list models)."
)
def chat(
    message: Annotated[str | None, typer.Argument(help="Start the chat with this message")] = None,
    print_prompt: Annotated[
        str | None,
        typer.Option(
            "--print",
            "-p",
            help="Run once and print only the answer. - reads the prompt from stdin",
        ),
    ] = None,
    json_mode: Annotated[
        bool, typer.Option("--json", help="With -p: one JSON event per line")
    ] = False,
    model: ModelOption = None,
    yolo: Annotated[bool, typer.Option("--yolo", help="Allow every action without asking")] = False,
    max_turns: Annotated[int, typer.Option("--max-turns", min=1)] = MAX_TURNS,
    continue_latest: Annotated[
        bool,
        typer.Option("--continue", "-c", help="Continue the latest session in this folder"),
    ] = False,
    resume: Annotated[
        str | None, typer.Option("--resume", "-r", help="Continue a session, by its id")
    ] = None,
    skills: Annotated[
        bool, typer.Option("--skills/--no-skills", help="List skills in the prompt")
    ] = True,
    advisor: Annotated[
        str | None,
        typer.Option("--advisor", help="A stronger model the working model may ask for advice"),
    ] = None,
    no_advisor: Annotated[
        bool, typer.Option("--no-advisor", help="Do not use the advisor in [advisor]")
    ] = False,
    notes: Annotated[
        bool, typer.Option("--notes", help="Keep project notes in .sheru/notes.md")
    ] = False,
    subagents: Annotated[
        bool,
        typer.Option("--subagents", help="Let the model hand tasks to fresh agents (`task`)"),
    ] = False,
    mcp: Annotated[
        bool | None,
        typer.Option("--mcp/--no-mcp", help="Use the MCP servers in mcp.json (off by default)"),
    ] = None,
    todo: Annotated[
        bool | None,
        typer.Option("--todo/--no-todo", help="Let the model keep a plan with `todo` (off)"),
    ] = None,
    show_version: Annotated[
        bool, typer.Option("--version", help="Print the version and exit")
    ] = False,
) -> None:
    """Start a coding agent in the current folder."""
    if show_version:
        print(f"sheru {package_version('sheru-cli')}")
        raise typer.Exit(0)
    if json_mode and print_prompt is None:
        stderr_console().print("--json needs -p PROMPT")
        raise typer.Exit(2)
    if needs_setup(model, print_prompt is not None):
        if print_prompt is not None:
            stderr_console().print(
                "No model is configured. Run `sheru` in a terminal once to choose one, or "
                "pass --model, or set SHERU_BASE_URL and SHERU_MODEL."
            )
            raise typer.Exit(2)
        if first_run.run_setup(check=check_model) is None:
            raise typer.Exit(0)
    session = open_session(resume, continue_latest)
    trusted = is_trusted(Path.cwd())
    if not trusted and fingerprint(Path.cwd()):
        if print_prompt is None:
            trusted = ask_trust()
        else:
            stderr_console().print(
                "This folder's own skills and settings were not loaded: trust it first in a chat."
            )
    with asyncio.Runner() as runner:
        resolved = setup(runner, model, trusted)
        chosen = None if no_advisor else find_advisor(resolved, advisor, trusted)
        features = Features(
            skills_on(skills),
            notes_on(notes),
            trusted=trusted,
            advisor=chosen,
            permissions=permissions_mode(),
            subagents=subagents_on(subagents),
            mcp=mcp_servers(mcp_on(mcp), trusted),
            mcp_on=mcp_on(mcp),
            todo=todo_on(todo),
        )
        if print_prompt == "-":  # keeps the prompt out of the process list
            print_prompt = sys.stdin.read()
        try:
            if print_prompt is not None:
                code = run_once(
                    runner, resolved, print_prompt, json_mode, yolo, max_turns, session, features
                )
                raise typer.Exit(code)
            run_chat(runner, resolved, message, yolo, max_turns, session, features)
        finally:
            if features.mcp is not None:  # stop the servers this session started
                runner.run(features.mcp.close())


def needs_setup(model: str | None, printing: bool) -> bool:
    """True when nothing says which model to use: no config file, option or variable."""
    if model or os.environ.get("SHERU_MODEL") or os.environ.get("SHERU_BASE_URL"):
        return False
    if first_run.config_path().is_file():
        return False
    return printing or sys.stdin.isatty()


def check_model(name: str) -> bool:
    """doctor's checks, for setup. The caller has already asked before a paid one."""
    console = Console(highlight=False, markup=False)

    def say(passed: bool | None, check: str, detail: str) -> None:
        mark, style = {True: ("✓", "green"), False: ("✗", "red"), None: ("i", "dim")}[passed]
        console.print(Text(f"{mark} {check}: {clean(detail)}", style=style))

    with asyncio.Runner() as runner:
        try:
            config = load_file()
            resolved = runner.run(with_model(resolve(name, config), config))
            return runner.run(doctor_checks.run_checks(resolved, say))
        except (ConfigError, ProviderError) as error:
            say(False, "Request", str(error))
            return False


@dataclass(frozen=True)
class Features:
    skills: bool
    notes: bool
    trusted: bool
    advisor: AdvisorSettings | None = None
    permissions: Mode = "guarded"
    subagents: bool = False
    mcp: Mcp | None = None  # the configured servers, kept even while MCP is off
    mcp_on: bool = False
    todo: bool = False


def permissions_mode() -> Mode:
    """`permissions` from the user's config.toml, or SHERU_PERMISSIONS. A project's own file
    cannot set it, so a folder cannot loosen what asks."""
    try:
        value = os.environ.get("SHERU_PERMISSIONS") or load_file().get("permissions", "guarded")
    except ConfigError as error:
        stderr_console().print(Text(f"Configuration: {error}", style="red"))
        raise typer.Exit(2) from error
    if value not in ("guarded", "ask", "full"):
        stderr_console().print(
            Text(
                f"Configuration: permissions must be guarded, ask or full, not {value!r}",
                style="red",
            )
        )
        raise typer.Exit(2)
    return internal_mode(value)


def find_advisor(worker: Resolved, choice: str | None, trusted: bool) -> AdvisorSettings | None:
    """The configured advisor, or exit with code 2. The project file cannot set one."""
    try:
        config = load_file()
        if trusted:  # setup() has already warned about any keys the project may not set
            config, _ = with_project(config, Path.cwd())
        return advisor_settings(config, worker, choice)
    except ConfigError as error:
        stderr_console().print(Text(f"Configuration: {error}", style="red"))
        raise typer.Exit(2) from error


def advisor_choice(settings: AdvisorSettings, confirm: Any = None) -> AdvisorChoice:
    assert settings.resolved.model is not None
    return AdvisorChoice(
        settings.resolved.provider,
        settings.resolved.model,
        max_calls=settings.max_calls,
        max_output_tokens=settings.max_output_tokens,
        confirm=confirm if settings.confirm else None,
        paid=settings.resolved.paid,
    )


def plural(count: int, word: str) -> str:
    return f"{count} {word}" + ("" if count == 1 else "s")


def advisor_summary(advisor: Advisor | None) -> str:
    if advisor is None or not advisor.calls:
        return ""
    cost = advisor.usage.cost_usd
    price = "local" if not advisor.paid else "cost unknown" if cost is None else f"${cost:.4f}"
    calls = plural(advisor.calls, "call")
    return f" · advisor {calls}, out {advisor.usage.output_tokens:,}, {price}"


def todo_command(rest: str, console: Console, agent: CodingAgent) -> None:
    """/todo shows the plan; /todo on and off add or remove the tool."""
    from sheru_coding.todo import render

    if rest in ("on", "off"):
        on = rest == "on"
        if on == agent.todo.on:
            console.print(f"The todo tool is already {rest}.")
            return
        agent.use_todo(on)
        console.print(
            Text(
                "The todo tool is on for this session: the model can keep a plan for work "
                "with several steps. `todo = true` in config.toml turns it on for every session."
                if on
                else "The todo tool is off for this session.",
                style="yellow" if on else "",
            )
        )
        console.print(
            Text(
                "The tool list changed, so the next request reads the conversation uncached.",
                style="dim",
            )
        )
        return
    if rest:
        console.print("Type /todo, /todo on or /todo off.")
        return
    state = "on" if agent.todo.on else "off"
    console.print(f"The todo tool is {state}." + ("" if agent.todo.on else " /todo on adds it."))
    if agent.todo.items:
        console.print(Text(render(agent.todo.items)))


def mcp_command(rest: str, runner: asyncio.Runner, console: Console, agent: CodingAgent) -> None:
    """/mcp shows the servers; on and off add or remove them; login and logout sign in."""
    word, _, name = rest.partition(" ")
    name = name.strip()
    if agent.mcp is None:
        console.print(
            "No MCP servers are configured. Add them to ~/.config/sheru/mcp.json; "
            "`sheru mcp list` checks them."
        )
        return
    if word in ("on", "off") and not name:
        on = word == "on"
        if on == agent.mcp_on:
            console.print(f"MCP is already {word}.")
            return
        agent.use_mcp(on)
        if on:
            connect_direct(runner, agent)
        console.print(
            Text(
                f"MCP is on for this session: {', '.join(agent.mcp.servers)}, through the `mcp` "
                "tool. `mcp = true` in config.toml turns it on for every session."
                if on
                else "MCP is off for this session.",
                style="yellow" if on else "",
            )
        )
        console.print(
            Text(
                "The tool list changed, so the next request reads the conversation uncached.",
                style="dim",
            )
        )
        return
    if word in ("login", "logout"):
        config = agent.mcp.servers.get(name)
        if config is None:
            console.print(f"Type /mcp {word} NAME, with one of: {', '.join(agent.mcp.servers)}")
            return
        try:
            if word == "login":
                console.print(f"Opening the browser to sign in to {name}...")
                runner.run(mcp_login(config))
                console.print(f"Signed in to {name}.")
            else:
                gone = runner.run(mcp_logout(config))
                console.print(f"Signed out of {name}." if gone else f"Not signed in to {name}.")
        except McpError as error:
            console.print(Text(f"{name}: {error}", style="red"))
        except KeyboardInterrupt:
            console.print(Text("\nStopped.", style="yellow"))
        return
    if rest:
        console.print("Type /mcp, /mcp on, /mcp off, /mcp login NAME or /mcp logout NAME.")
        return
    state = "on" if agent.mcp_on else "off"
    console.print(f"MCP is {state}." + ("" if agent.mcp_on else " /mcp on adds the `mcp` tool."))
    for server, config in agent.mcp.servers.items():
        login_state = runner.run(mcp_signed_in(config))
        console.print(
            f"  {server}: {config.description or config.url or config.command}"
            + (f" ({login_state})" if login_state else "")
        )


def subagents_command(rest: str, console: Console, agent: CodingAgent) -> None:
    """/subagents shows them; /subagents on and off add or remove the task tool."""
    if rest in ("on", "off"):
        on = rest == "on"
        if on == agent.subagents_on:
            console.print(f"Subagents are already {rest}.")
            return
        agent.use_subagents(on)
        console.print(
            Text(
                "Subagents are on for this session: the model can call `task`, with explore "
                "(reads only, asks nothing) or worker (can change files, and asks as usual). "
                "`subagents = true` in config.toml turns them on for every session."
                if on
                else "Subagents are off for this session.",
                style="yellow" if on else "",
            )
        )
        console.print(
            Text(
                "The tool list changed, so the next request reads the conversation uncached.",
                style="dim",
            )
        )
        return
    if rest:
        console.print("Type /subagents, /subagents on or /subagents off.")
        return
    state = "on" if agent.subagents_on else "off"
    used = tasks_summary(agent.subagents).removeprefix(" · ")
    console.print(
        f"Subagents are {state}."
        + (f" So far {used}." if used else "")
        + ("" if agent.subagents_on else " /subagents on adds the task tool.")
    )


def tasks_summary(children: Subagents | None) -> str:
    """For the footer: what subagents used, apart from the agent's own tokens."""
    if children is None or not children.tasks:
        return ""
    u = children.usage
    price = "" if u.cost_usd is None or not u.cost_usd else f", ${u.cost_usd:.4f}"
    return (
        f" · {plural(children.tasks, 'task')}: in {u.input_tokens + u.cache_write_tokens:,}, "
        f"out {u.output_tokens:,}{price}"
    )


def child_sessions(session: Recorder) -> Callable[[str], Any]:
    """Each subagent gets its own session, linked to this one: `sheru sessions show` lists it."""

    def start(kind: str) -> Any:
        child = session.store.create(Path.cwd(), parent_session_id=session.session_id)
        return Recorder(session.store, child).record

    return start


def ask_trust() -> bool:
    """A project's skills are instructions someone else may have written: ask before loading."""
    try:
        answer = input(
            "This folder has its own skills or settings, in .sheru/. Read them first if you did "
            "not write them. Trust this folder? [y/N] "
        )
    except EOFError:
        return False
    if answer.strip().lower() in ("y", "yes"):
        trust(Path.cwd())
        return True
    return False


def open_session(resume: str | None, continue_latest: bool) -> Recorder:
    """The session to save to: a given one, the latest here, or a new one. Exits 2 if none."""
    store = SessionStore()
    if resume:
        found = store.find(resume)
        if found is None:
            stderr_console().print(f"No single session starts with {clean(resume)}")
            raise typer.Exit(2)
        return Recorder(store, found.id)
    if continue_latest:
        found = store.latest(Path.cwd())
        if found is None:
            stderr_console().print("No session to continue in this folder")
            raise typer.Exit(2)
        return Recorder(store, found.id)
    return Recorder(store, store.create(Path.cwd()))


def run_once(
    runner: asyncio.Runner,
    resolved: Resolved,
    prompt: str,
    json_mode: bool,
    yolo: bool,
    turns: int,
    session: Recorder,
    features: Features,
) -> int:
    """Print and JSON modes. No one can approve anything, so whatever would ask is denied."""
    assert resolved.model is not None
    answer = ""
    usage = Usage()
    cost: float | None = 0.0  # None once any request's cost is unknown
    turn_count = 0

    async def emit(event: AgentEvent) -> None:
        nonlocal answer, turn_count, cost
        await session.record(event)
        if isinstance(event, MessageAdded) and isinstance(event.message, AssistantMessage):
            answer = event.message.text
        if isinstance(event, TurnEnd):
            turn_count += 1
            for field in (
                "input_tokens",
                "cache_read_tokens",
                "cache_write_tokens",
                "output_tokens",
            ):
                setattr(usage, field, getattr(usage, field) + getattr(event.usage, field))
            cost = (
                None
                if cost is None or event.usage.cost_usd is None
                else cost + event.usage.cost_usd
            )
        if json_mode:
            print(event.model_dump_json(), flush=True)

    agent = CodingAgent(
        resolved.provider,
        resolved.model,
        Path.cwd(),
        None,
        emit,
        yolo=yolo,
        permissions=features.permissions,
        max_turns=turns,
        keep_background=keep_background(),
        summaries=summaries(),
        skills=features.skills,
        trusted=features.trusted,
        notes=features.notes,
        advisor=once_advisor(features.advisor),
        subagents=features.subagents,
        record_child=child_sessions(session),
        mcp=features.mcp,
        mcp_on=features.mcp_on,
        todo=features.todo,
    )
    connect_direct(runner, agent)
    agent.messages = session.load()
    try:
        end = runner.run(agent.prompt(prompt))
    except KeyboardInterrupt:
        end = AgentEnd(reason="cancelled")
    children = agent.subagents
    if children is not None:  # the total includes the children's tokens (spec 05)
        for field in ("input_tokens", "cache_read_tokens", "cache_write_tokens", "output_tokens"):
            setattr(usage, field, getattr(usage, field) + getattr(children.usage, field))
        extra = children.usage.cost_usd
        cost = None if cost is None or extra is None else cost + extra
    if json_mode:
        result: dict[str, Any] = {
            "type": "result",
            "answer": answer,
            "reason": end.reason,
            "error": end.error,
            "turns": turn_count,
            "usage": usage.model_copy(
                update={"cost_usd": cost if turn_count else None}
            ).model_dump(),
        }
        if features.todo:  # only then, so the format is unchanged without it
            result["todo"] = {
                "updates": agent.todo.updates,
                "reminders": agent.todo.reminders,
                "steps": len(agent.todo.items),
            }
        if children is not None:  # only then, so the format is unchanged without them
            result["subagents"] = {"tasks": children.tasks, "usage": children.usage.model_dump()}
        if agent.advisor is not None:  # only then, so the format is unchanged without one
            result["advisor"] = {
                "model": agent.advisor.model.id,
                "calls": agent.advisor.calls,
                "usage": agent.advisor.usage.model_dump(),
            }
        print(json.dumps(result), flush=True)
    else:
        if answer:
            print(answer)
        if end.reason != "done":
            stderr_console().print(
                f"Stopped: {end.reason}" + (f" ({end.error})" if end.error else "")
            )
    return EXIT_CODES[end.reason]


def once_advisor(settings: AdvisorSettings | None) -> AdvisorChoice | None:
    """Print mode has no one to confirm, so an advisor that must ask is left out."""
    if settings is None:
        return None
    if settings.confirm:
        stderr_console().print(
            Text(
                f"The advisor {settings.resolved.label} was not used: it would send the "
                "conversation to another provider, and no one can confirm. Set confirm = false "
                "in [advisor]."
            )
        )
        return None
    return advisor_choice(settings)


def run_chat(
    runner: asyncio.Runner,
    resolved: Resolved,
    first: str | None,
    yolo: bool,
    turns: int,
    session: Recorder,
    features: Features,
) -> None:
    assert resolved.model is not None
    console = Console(highlight=False, markup=False)
    # Line editing only on a real terminal: piped input and tests read plain lines.
    prompts, skipped = templates.find(Path.cwd(), features.trusted, COMMANDS)
    for warning in skipped:
        console.print(Text(warning, style="yellow"))
    history = Path(os.environ.get("SHERU_HISTORY", str(HISTORY)))
    words = lambda: COMMANDS | {"/" + name for name in prompts}  # noqa: E731
    editing = Editing(words, Path.cwd(), history) if sys.stdin.isatty() else None
    reader = LineReader(remember=editing.remember if editing else lambda line: None)
    totals = Totals(resolved.model, resolved.label)
    display = ChatDisplay(console, totals, local=not resolved.paid, ask=reader.ask)
    display.keep = reader.keep
    display.hint = lambda error: missing_model_hint(
        totals.label, error, load_config(features.trusted)
    )
    reader.on_queued = (
        lambda line: console.print(
            Text(
                f"  (queued for the prompt: {clean(line)[:60]})"
                if line.lstrip().startswith(("/", "!"))  # commands wait for the chat prompt
                else f"  (queued for the next turn: {clean(line)[:60]})",
                style="dim",
            )
        )
    )

    async def emit(event: AgentEvent) -> None:
        await session.record(event)
        await display.emit(event)

    agent = CodingAgent(
        resolved.provider,
        resolved.model,
        Path.cwd(),
        display.approve,
        emit,
        yolo=yolo,
        permissions=features.permissions,
        max_turns=turns,
        keep_background=keep_background(),
        summaries=summaries(),
        skills=features.skills,
        trusted=features.trusted,
        notes=features.notes,
        advisor=chat_advisor(features.advisor, console, display),
        subagents=features.subagents,
        record_child=child_sessions(session),
        mcp=features.mcp,
        mcp_on=features.mcp_on,
        todo=features.todo,
    )
    connect_direct(runner, agent)
    agent.messages = session.load()
    display.extra = lambda: advisor_summary(agent.advisor) + tasks_summary(agent.subagents)
    agent.config.hooks.append(
        Queued(
            reader,
            lambda n: display.note(f"Sending {n} queued message{'s' if n > 1 else ''}"),
        )
    )
    mode = shown_mode("yolo" if yolo else agent.permissions.mode)
    console.print(
        banner(
            package_version("sheru-cli"),
            resolved.label,
            str(Path.cwd()),
            f"Permissions: {mode} · /help for commands · Ctrl+D to quit",
            color=console.color_system is not None and not console.no_color,
        )
    )
    if agent.messages:
        count = sum(isinstance(m, UserMessage) for m in agent.messages)
        console.print(
            Text(f"Continuing session {session.session_id}: {count} messages", style="dim")
        )
    interrupted = False
    pending = first
    pasted: list[ImageBlock] = []
    ran: list[str] = []  # output of ! commands, sent with the next message
    kind = thinking.style(provider_settings(load_config(features.trusted), resolved.provider_name))
    while True:
        if agent.permissions.mode == "yolo":
            console.print(Text(FULL_WARNING, style="bold red"))
        try:
            text = pending if pending is not None else reader.next("\n> ")
        except EOFError:
            say_resume(console, session)
            return
        except KeyboardInterrupt:
            if interrupted:
                say_resume(console, session)
                return
            console.print("\n(Press Ctrl+C again to exit)")
            interrupted = True
            continue
        pending = None
        interrupted = False
        text = text.strip()
        if not text:
            continue
        if text.startswith("!"):
            if note := run_yourself(text, console, agent.context.budget.result_chars):
                ran.append(note)
            continue
        if text.split()[0] == "/paste":
            pasted += paste(console, resolved.model.image_input)
            continue
        name, _, rest = text.partition(" ")
        if name.startswith("/") and name[1:] in prompts and name not in COMMANDS:
            text = templates.expand(prompts[name[1:]], rest)
            name, rest = "", ""
        if name == "/later":
            if not rest.strip():
                console.print("Write the message after it: /later run the full test suite")
                continue
            text, name = rest.strip(), ""
        if name == "/help":
            console.print(HELP + prompts_help(prompts))
            continue
        if name in ("/copy", "/export"):
            out_command(name, rest.strip(), console, session, agent)
            continue
        if name in ("/fork", "/clone"):
            copy_session(name, rest.strip(), console, session, agent)
            continue
        if name in ("/new", "/resume", "/name", "/session"):
            session_command(name, rest.strip(), console, session, agent, display)
            continue
        if name == "/thinking":
            thinking_command(rest.strip(), console, agent, kind)
            continue
        if name == "/tree":
            tree(text, console, session, agent)
            continue
        if name == "/context":
            show_context(console, agent)
            continue
        if name == "/compact":
            try:
                runner.run(compact(console, agent, rest.strip()))
            except KeyboardInterrupt:
                console.print(Text("\nStopped.", style="yellow"))
            continue
        if name == "/model":
            if rest.strip():
                resolved = switch_model(runner, console, agent, display, resolved, rest, features)
            else:
                resolved = pick_model(runner, console, agent, display, resolved, reader, features)
            kind = thinking.style(
                provider_settings(load_config(features.trusted), resolved.provider_name)
            )
            continue
        if name == "/advisor":
            if rest.strip():
                advisor_command(rest.strip(), console, agent, features)
            else:
                pick_advisor(console, agent, reader, features)
            continue
        if name == "/login":
            if added := login_command(console, reader):  # then choose one of its models
                resolved = pick_model(
                    runner, console, agent, display, resolved, reader, features, only=added
                )
                kind = thinking.style(
                    provider_settings(load_config(features.trusted), resolved.provider_name)
                )
            continue
        if name == "/logout":
            logout_command(rest.strip(), console)
            continue
        if name == "/permissions":
            permissions_command(rest.strip(), console, agent, reader.next)
            continue
        if name == "/subagents":
            subagents_command(rest.strip(), console, agent)
            continue
        if name == "/todo":
            todo_command(rest.strip(), console, agent)
            continue
        if name == "/mcp":
            mcp_command(rest.strip(), runner, console, agent)
            continue
        if name == "/setup":
            console.print(SETUP_MOVED)
            continue
        if name and is_command(text):
            if handle_command(text, console, display):
                say_resume(console, session)
                return
            continue
        images = pasted + attached(text, console, resolved.model.image_input)
        pasted = []
        if ran:
            text, ran = "\n\n".join([*ran, text]), []
        reader.working = True
        try:
            runner.run(agent.prompt(text, images))
        except KeyboardInterrupt:
            console.print(Text("\nStopped.", style="yellow"))
        finally:
            reader.working = False


def show_context(console: Console, agent: CodingAgent) -> None:
    """What fills the window, part by part. Estimates: about 4 characters per token."""
    window = agent.config.model.context_window
    budget = agent.context.budget
    console.print(f"Context window {window:,} tokens · estimates, at 4 characters a token")
    for name, tokens in agent.context_parts():
        console.print(f"  {name:<30} {tokens:>8,}  {100 * tokens / window:5.1f}%")
    used = agent.context_used()
    console.print(
        Text(f"  {'Now in use':<30} {used:>8,}  {100 * used / window:5.1f}%", style="bold")
    )
    if agent.messages:
        console.print(
            Text(
                "  The total is the server's count at the last request, plus newer messages. "
                "It includes what the parts leave out: the chat template, and thinking.",
                style="dim",
            )
        )
    console.print(
        Text(
            f"Kept free for the reply: {budget.reserve:,}. Old tool results are elided above "
            f"{budget.usable:,}, and the conversation is summarized if still above "
            f"{budget.summarize_above:,}.",
            style="dim",
        )
    )


async def compact(console: Console, agent: CodingAgent, focus: str) -> None:
    if not agent.messages:
        console.print("Nothing to compact yet.")
        return
    before = agent.context_used()
    if await agent.compact(focus):
        console.print(
            Text(f"Compacted: about {before:,} → {agent.context_used():,} tokens", style="dim")
        )
    else:
        console.print("Nothing was compacted: the conversation is short, or the summary failed.")


def switch_model(
    runner: asyncio.Runner,
    console: Console,
    agent: CodingAgent,
    display: ChatDisplay,
    resolved: Resolved,
    name: str,
    features: Features,
    reported: dict[str, Any] | None = None,
) -> Resolved:
    """/model NAME: continue with another model. Returns the model now in use.

    `reported` is what the provider said about the model, such as its context length. Your
    own [models."NAME"] settings win over it."""
    name = name.strip()
    if not name:
        console.print(f"Model: {resolved.label}. /model NAME switches; `sheru models` lists them.")
        return resolved
    try:
        config = with_reported(load_config(features.trusted), name, reported)
        new = runner.run(with_model(resolve(name, config), config))
    except (ConfigError, ProviderError) as error:
        console.print(Text(f"Not switched: {error}", style="red"))
        return resolved
    assert new.model is not None
    agent.switch_model(new.provider, new.model)
    display.totals.model, display.local = new.model, not new.paid
    display.totals.label = new.label
    used = agent.context_used()
    console.print(
        Text(
            f"Now using {new.label}. Its prompt cache starts empty, so the next request reads "
            f"the whole conversation, about {used:,} tokens, uncached.",
            style="yellow",
        )
    )
    if new.paid and not resolved.paid:
        console.print(
            Text(f"{new.label} is a paid provider: requests now cost money.", style="yellow")
        )
    if used > agent.context.budget.usable:
        console.print(
            Text(
                "The conversation is larger than this model's window, so it will be shortened "
                "before the next request.",
                style="yellow",
            )
        )
    return new


def chat_advisor(
    settings: AdvisorSettings | None, console: Console, display: ChatDisplay
) -> AdvisorChoice | None:
    if settings is None:
        return None
    label = settings.resolved.label

    async def confirm() -> bool:
        display.note(
            f"The model wants advice from {label}. That sends parts of this conversation, and "
            "project files the model chooses, to that provider."
        )
        while True:
            try:
                typed = display.ask("  Allow it for this session? [y/N] ").strip()
            except EOFError:
                return False
            if typed.lower() in ("", "y", "yes", "n", "no"):
                return typed.lower() in ("y", "yes")
            # Most likely a message, or text left on the terminal that the answer joined. It
            # is sent next, and the question is asked again: a no takes the advisor away.
            display.keep(typed)
            display.note("Your message is sent next. Answer y or n.")

    return advisor_choice(settings, confirm)


SETUP_MOVED = (
    "Setup runs the first time you start sheru. Since then: /login adds a provider, /model "
    "chooses the model and can save it as the default, and /advisor chooses the advisor, or "
    "/advisor remove takes it out."
)


def remove_advisor(console: Console, agent: CodingAgent) -> None:
    """/advisor remove: out of config.toml, and off for the rest of this session."""
    path = first_run.config_path()
    config = first_run.load_file(path)
    if (config.get("advisor") or {}).get("model"):
        first_run.write_config(first_run.merged(config, None, None, remove_advisor=True), path)
        console.print(f"The advisor is removed from {path}.")
    else:
        console.print("No advisor is saved.")
    if agent.advisor is not None:
        agent.use_advisor(False)
        console.print("It is off for the rest of this session too.")


def missing_model_hint(
    label: str, error: str, config: dict[str, Any], lister: catalog.Lister = catalog.list_provider
) -> str | None:
    """When a server on your side says it has no such model, say which of your servers has it."""
    if "404" not in error or "not found" not in error.lower() or "/" not in label:
        return None
    provider, model = label.split("/", 1)
    settings = provider_settings(config, provider)
    if catalog.paid(settings):
        return None
    where = f"{provider} at {settings.get('base_url')}"
    listing = catalog.available(config, lister)
    found = [m for m in listing.models if m.name.split("/", 1)[1] == model and m.name != label]
    if not found:
        return f"{where} has no model {model}. /model lists the models you can reach."
    names = [m.name.split("/", 1)[0] for m in found]
    has = "; ".join(
        f"{name} at {listing.addresses.get(name, 'its address')} has it: /model {m.name}"
        for name, m in zip(names, found, strict=True)
    )
    return f"{where} has no model {model}. {has}"


def with_reported(
    config: dict[str, Any], name: str, reported: dict[str, Any] | None
) -> dict[str, Any]:
    if not reported:
        return config
    models = dict(config.get("models", {}))
    models[name] = reported | models.get(name, {})
    return config | {"models": models}


def chat_prompts(reader: LineReader) -> first_run.Prompts:
    return first_run.Prompts(ask=reader.ask, secret=reader.ask_hidden, say=print)


def save_choice(console: Console, chosen: catalog.Offered, advisor: bool) -> None:
    """Make a model the default for new sessions, or the advisor, in config.toml."""
    path = first_run.config_path()
    choice = first_run.Choice(chosen.name, model_table=chosen.settings())
    config = first_run.load_file(path)
    if chosen.settings() and chosen.name in config.get("models", {}):
        choice.model_table = {}  # settings you wrote stay as they are
    new = first_run.merged(config, None if advisor else choice, choice if advisor else None)
    first_run.write_config(new, path)
    console.print(f"Saved in {path}.")


def pick_model(
    runner: asyncio.Runner,
    console: Console,
    agent: CodingAgent,
    display: ChatDisplay,
    resolved: Resolved,
    reader: LineReader,
    features: Features,
    only: str | None = None,
) -> Resolved:
    """/model: list every model you can reach, and switch to the one chosen. `only` lists one
    provider's, as /login does after adding it."""
    try:
        return _pick_model(runner, console, agent, display, resolved, reader, features, only)
    except (EOFError, KeyboardInterrupt):  # cancels the list, not the chat
        console.print("\nNothing changed.")
        return resolved


def _pick_model(
    runner: asyncio.Runner,
    console: Console,
    agent: CodingAgent,
    display: ChatDisplay,
    resolved: Resolved,
    reader: LineReader,
    features: Features,
    only: str | None = None,
) -> Resolved:
    if only:
        console.print(f"Model: {resolved.label}. Choose one of {only}'s models, or press Enter.")
    else:
        console.print(f"Model: {resolved.label}. Asking the providers you can reach...")
    listing = catalog.available(load_config(features.trusted))
    if only:
        listing.models = [m for m in listing.models if m.name.startswith(only + "/")]
    for problem in listing.problems:
        console.print(Text(problem, style="dim"))
    chosen = catalog.choose(chat_prompts(reader), listing, keep=resolved.label)
    if chosen is None:
        return resolved
    new = switch_model(
        runner, console, agent, display, resolved, chosen.name, features, chosen.settings()
    )
    if new is not resolved and yes(reader, f"Make {chosen.name} the default for new sessions?"):
        save_choice(console, chosen, advisor=False)
    return new


def pick_advisor(
    console: Console, agent: CodingAgent, reader: LineReader, features: Features
) -> None:
    """/advisor: its state, then the list to choose it from."""
    try:
        _pick_advisor(console, agent, reader, features)
    except (EOFError, KeyboardInterrupt):  # cancels the list, not the chat
        console.print("\nNothing changed.")


def _pick_advisor(
    console: Console, agent: CodingAgent, reader: LineReader, features: Features
) -> None:
    advisor_command("", console, agent, features)
    listing = catalog.available(load_config(features.trusted))
    for problem in listing.problems:
        console.print(Text(problem, style="dim"))
    keep = agent.advisor.model.id if agent.advisor else None
    chosen = catalog.choose(chat_prompts(reader), listing, keep=keep)
    if chosen is None:
        return
    if agent.advisor is not None:
        advisor_command(chosen.name, console, agent, features, chosen.settings())
        if yes(reader, f"Keep {chosen.name} as the advisor for new sessions too?"):
            save_choice(console, chosen, advisor=True)
        return
    # The advisor's tool is part of the prompt, which is fixed when a session starts.
    if yes(reader, f"Save {chosen.name} as the advisor? It joins when you next start sheru."):
        save_choice(console, chosen, advisor=True)


def yes(reader: LineReader, question: str) -> bool:
    return reader.ask(f"{question} [y/N] ").strip().lower() in ("y", "yes")


LOGIN_CHOICES = [
    "OpenRouter: many models from many vendors",
    "Anthropic: Claude models",
    "OpenAI",
    "A model server at an address: local, or hosted with an OpenAI-style API",
]


def login_command(console: Console, reader: LineReader) -> str | None:
    """/login: add a provider. Returns its name, for its models to be offered at once."""
    prompts = chat_prompts(reader)
    try:
        index = first_run.pick(prompts, "Which provider?", LOGIN_CHOICES)
        if index == 3:
            name = first_run.add_server(prompts)
        else:
            name = ("openrouter", "anthropic", "openai")[index]
            sign_in = sign_in_openrouter if name == "openrouter" else None
            if name == "anthropic":
                value = first_run.anthropic_key(prompts)
            else:
                value = first_run.key_value(prompts, name, sign_in)
            if value:
                keys.set_key(name, value)
                console.print(f"Saved the key in {keys.auth_path()}, readable only by you.")
    except SignInError as error:
        console.print(Text(f"Sign-in did not finish: {error}. Nothing was changed.", style="red"))
        return None
    except (EOFError, KeyboardInterrupt):
        console.print("\nStopped. Nothing more was changed.")
        return None
    return name


def logout_command(name: str, console: Console) -> None:
    stored = sorted(keys.load())
    if not name:
        listed = ", ".join(stored) or "none"
        console.print(f"Stored keys: {listed}. /logout NAME removes one.")
        return
    if keys.remove(name):
        console.print(f"Removed the key for {name}. A key in its environment variable still works.")
    else:
        console.print(f"No stored key for {name}. Stored keys: {', '.join(stored) or 'none'}.")


def advisor_command(
    rest: str,
    console: Console,
    agent: CodingAgent,
    features: Features,
    reported: dict[str, Any] | None = None,
) -> None:
    advisor = agent.advisor
    if rest == "remove":
        remove_advisor(console, agent)
        return
    if advisor is None:
        console.print(
            Text(  # Text, so Rich does not read [advisor] as a style
                "No advisor in this session. Choose one from the list below, or start with "
                "--advisor provider/name."
                if not rest
                else "No advisor in this session. /advisor alone lists models to choose one."
            )
        )
        return
    if rest == "off":
        agent.use_advisor(False)
        console.print(
            "The advisor is off for this session: the model no longer sees its tool. "
            "/advisor on brings it back."
        )
    elif rest == "on":
        agent.use_advisor(True)
        console.print(f"The advisor {advisor.model.id} is on.")
    elif rest:
        try:
            chosen = resolve(rest, with_reported(load_file(), rest, reported))
        except ConfigError as error:
            console.print(Text(f"Configuration: {error}", style="red"))
            return
        if chosen.model is None:
            console.print("Name the advisor's model, as provider/name.")
            return
        advisor.provider, advisor.model, advisor.paid = chosen.provider, chosen.model, chosen.paid
        console.print(f"The advisor is now {chosen.label}.")
    else:
        state = "on" if advisor.enabled and advisor.allowed is not False else "off"
        console.print(
            f"Advisor {advisor.model.id} ({state}): {plural(advisor.calls, 'call')} so far, "
            f"at most {advisor.max_calls} per message." + advisor_summary(advisor)
        )


def say_resume(console: Console, session: Recorder) -> None:
    if session.store.head(session.session_id):
        console.print(Text(f"\nContinue later with: sheru -r {session.session_id}", style="dim"))


def run_yourself(text: str, console: Console, limit: int) -> str | None:
    """!CMD runs a command you typed, in the project folder, and returns a note for your next
    message: the command and its output, cut to `limit` characters. !!CMD returns None.

    You typed it, so nothing asks first, as in your own terminal. It cannot read the
    keyboard, which the chat is reading, so a command that waits for input gets none."""
    private = text.startswith("!!")
    command = text[2 if private else 1 :].strip()
    if not command:
        console.print("Write a command after !, such as !git status.")
        return None
    output: list[str] = []
    try:
        with subprocess.Popen(
            command,
            shell=True,
            cwd=Path.cwd(),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        ) as process:
            assert process.stdout is not None
            for line in process.stdout:
                console.print(Text(line.rstrip("\n")))
                output.append(line)
        code = process.returncode
    except KeyboardInterrupt:
        console.print(Text("\nStopped.", style="yellow"))
        return None
    console.print(Text(f"[exit code {code}]", style="dim"))
    if private:
        return None
    shown = "".join(output).rstrip()
    if len(shown) > limit:  # keep the end, as the bash tool does: errors come last
        shown = f"[First {len(shown) - limit:,} characters cut]\n" + shown[-limit:]
    console.print(Text("(this goes with your next message; !! keeps it out)", style="dim"))
    return f"I ran `{command}` myself (exit code {code}):\n```\n{shown}\n```"


def session_command(
    name: str,
    rest: str,
    console: Console,
    session: Recorder,
    agent: CodingAgent,
    display: ChatDisplay,
) -> None:
    """/new, /resume, /name and /session. Switching changes which session the chat saves to,
    so everything that records, subagents included, follows."""
    store = session.store
    if name == "/new":
        session.session_id = store.create(Path.cwd())
        agent.messages = []
        agent.todo.load(agent.messages)  # the old session's plan stays with it
        console.print(f"New session {session.session_id}. The last one stays saved.")
    elif name == "/resume" and not rest:
        found = [info for info in store.recent(Path.cwd()) if info.id != session.session_id]
        if not found:
            console.print("No other sessions in this folder.")
        for info in found[:10]:
            when = info.created_at[:16].replace("T", " ")
            console.print(f"{info.id[:8]}  {when}  {clean(info.title or '')[:60]}")
        if found:
            console.print(
                Text("/resume ID switches to one; the start of its id is enough.", style="dim")
            )
    elif name == "/resume":
        info = store.find(rest)
        if info is None:
            console.print(f"No single session starts with {clean(rest)}")
            return
        session.session_id = info.id
        agent.messages = session.load()
        agent.todo.load(agent.messages)  # this session's plan, not the last one's
        count = sum(isinstance(m, UserMessage) for m in agent.messages)
        console.print(f"Switched to session {info.id}: {count} messages. {clean(info.title or '')}")
        if info.cwd != str(Path.cwd()):
            console.print(
                Text(f"It was started in {info.cwd}; its paths may not fit here.", style="yellow")
            )
    elif name == "/name":
        if not rest:
            console.print("Write the name after it: /name fixing the parser")
            return
        store.rename(session.session_id, rest[:80])
        console.print(f"Named: {clean(rest[:80])}")
    else:
        info = store.find(session.session_id)
        count = sum(isinstance(m, UserMessage) for m in agent.messages)
        console.print(f"Session {session.session_id}")
        console.print(f"Name: {clean((info.title if info else None) or '(none yet)')}")
        console.print(f"Messages: {count} of yours, {len(agent.messages)} in all")
        console.print(display.totals.footer(display.local))


def thinking_command(level: str, console: Console, agent: CodingAgent, kind: str) -> None:
    """/thinking shows the setting; /thinking LEVEL or /thinking budget N changes it."""
    model = agent.config.model
    if not level:
        console.print(f"Thinking: {thinking.current(model)}. {THINKING_CHOICES[kind]}")
        return
    word, _, amount = level.partition(" ")
    if word == "budget":
        amount = amount.strip()
        if amount == "off":
            new = thinking.with_budget(model, None)
        elif not amount.isdigit():
            console.print(
                Text("Use /thinking budget TOKENS, or /thinking budget off.", style="red")
            )
            return
        elif why := thinking.budget_problem(kind, model, int(amount)):
            console.print(Text(why, style="red"))
            return
        else:
            new = thinking.with_budget(model, int(amount))
    elif level == "default":
        new = thinking.apply(model, kind, None)
    elif why := thinking.problem(kind, level):
        console.print(Text(why, style="red"))
        return
    else:
        new = thinking.apply(model, kind, level)
    agent.switch_model(agent.config.provider, new)
    console.print(
        f"Thinking: {thinking.current(new)}. The next request misses the prompt cache once."
    )


THINKING_CHOICES = {
    "local": (
        "/thinking off or on, or default. A local chat template has no levels. "
        "/thinking budget TOKENS caps it in each reply, or budget off."
    ),
    "anthropic": "/thinking low, medium or high, or default.",
    "openai": "/thinking low, medium or high, or default.",
    "openrouter": "/thinking low, medium or high, or default.",
    "responses": "/thinking low, medium or high, or default.",
}


def prompts_help(prompts: dict[str, templates.Template]) -> str:
    if not prompts:
        return ""
    lines = [f"/{name:<9}{clean(t.description)[:70]}" for name, t in sorted(prompts.items())]
    return "\nYour prompts (~/.config/sheru/prompts, .sheru/prompts):\n" + "\n".join(lines)


def out_command(name: str, rest: str, console: Console, session: Recorder, agent: CodingAgent):
    """/copy puts the last answer on the clipboard; /export writes the session to a file."""
    if name == "/copy":
        answer = share.last_answer(agent.messages)
        console.print(share.copy(answer) if answer else "No answer to copy yet.")
        return
    # Every message recorded on this branch, not agent.messages, which compaction shortens.
    recorded = [
        MESSAGE.validate_json(entry.data)
        for entry in session.store.path(session.session_id)
        if entry.kind == "message"
    ]
    if not recorded:
        console.print("Nothing to export yet.")
        return
    path = Path(rest).expanduser() if rest else Path(f"sheru-{session.session_id}.md")
    info = session.store.find(session.session_id)
    title = (info.title if info else None) or f"Sheru session {session.session_id}"
    try:
        written = share.export(recorded, path, title)
    except OSError as error:
        console.print(Text(f"Not written: {error}", style="red"))
        return
    console.print(f"Wrote {written}. Read it before sharing: it holds every command and result.")


def your_messages(session: Recorder) -> list[tuple[Any, UserMessage]]:
    """Your messages on this branch, with their entries, oldest first."""
    return [
        (entry, message)
        for entry in session.store.path(session.session_id)
        if entry.kind == "message"
        and isinstance(message := MESSAGE.validate_json(entry.data), UserMessage)
    ]


def list_messages(console: Console, prompts: list[tuple[Any, UserMessage]]) -> None:
    if not prompts:
        console.print("No messages yet.")
    for number, (_, message) in enumerate(prompts, 1):
        console.print(f"{number:>3}. {clean(' '.join(message.text.split()))[:90]}")


def copy_session(name: str, rest: str, console: Console, session: Recorder, agent: CodingAgent):
    """/clone copies the session; /fork N copies it up to just before your message N. Either
    way the chat goes on in the copy, and the original stays as it was."""
    store, old = session.store, session.session_id
    info = store.find(old)
    title = (info.title if info else None) or "session"
    if name == "/clone":
        new = store.copy(old, Path.cwd(), title=f"{title} (copy)"[:80])
        shown = ""
    else:
        prompts = your_messages(session)
        if not rest:
            list_messages(console, prompts)
            if prompts:
                console.print(
                    Text("/fork N starts a new session from before message N.", style="dim")
                )
            return
        if not rest.isdigit() or not 1 <= int(rest) <= len(prompts):
            console.print(f"Give a number from 1 to {len(prompts)}.")
            return
        entry, message = prompts[int(rest) - 1]
        new = store.copy(old, Path.cwd(), before=entry.id, title=f"{title} (fork)"[:80])
        shown = message.text
    session.session_id = new
    agent.messages = session.load()
    agent.todo.load(agent.messages)
    console.print(f"Now in session {new}, a copy of {old}, which is unchanged.")
    if shown:
        console.print(Text("Your message was, to edit and send again:", style="dim"))
        console.print(Text(clean(shown)))


def tree(text: str, console: Console, session: Recorder, agent: CodingAgent) -> None:
    """/tree lists your messages; /tree N continues from just before message N."""
    prompts = your_messages(session)
    words = text.split()
    if len(words) == 1:
        list_messages(console, prompts)
        return
    if not words[1].isdigit() or not 1 <= int(words[1]) <= len(prompts):
        console.print(f"Give a number from 1 to {len(prompts)}.")
        return
    entry, message = prompts[int(words[1]) - 1]
    session.store.branch(session.session_id, entry.parent_id)
    agent.messages = session.load()
    agent.todo.load(agent.messages)  # the plan of this branch, not of the one left
    console.print(
        Text(
            f"Continuing from before message {words[1]}. Your next message takes its place; "
            "the old branch is kept.",
            style="dim",
        )
    )


def is_command(text: str) -> bool:
    """A dropped file's path also starts with "/", so a known command name decides."""
    first = text.split()[0]
    return first in COMMANDS or (first.startswith("/") and not Path(first).expanduser().exists())


CANNOT_SEE = (
    "This model cannot see images, so none was attached. If it can, set image_input = true "
    "for it in the config file; `sheru doctor` checks."
)


def attached(text: str, console: Console, sees_images: bool) -> list[ImageBlock]:
    paths = attach.image_paths(text, Path.cwd())
    if not paths:
        return []
    if not sees_images:
        console.print(Text(CANNOT_SEE, style="yellow"))
        return []
    images, notes = attach.load(paths)
    for note in notes:
        console.print(Text(note, style="dim" if note.startswith("Attached") else "yellow"))
    return images


def paste(console: Console, sees_images: bool) -> list[ImageBlock]:
    if not sees_images:
        console.print(Text(CANNOT_SEE, style="yellow"))
        return []
    try:
        image = attach.clipboard_image()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        console.print(Text(str(error), style="yellow"))
        return []
    size = len(image.data) * 3 // 4 // 1000
    console.print(
        Text(f"Attached the clipboard image ({size} KB) to your next message", style="dim")
    )
    return [image]


PERMISSION_MODES = {
    "guarded": "ordinary work runs. Asks before deleting, installing, the network, git push, "
    "and files outside the project or holding secrets",
    "ask": "asks before anything that does not just read inside the project",
    "full": "every action runs without asking, as with --yolo. For work you will not watch, "
    "in a project you can restore",
}
CHOOSABLE = ("guarded", "ask", "full")
FULL_WARNING = "Full permissions: every action runs without asking"


def shown_mode(mode: Mode) -> str:
    """The name people see: the mode called yolo inside, after --yolo, is "full"."""
    return "full" if mode == "yolo" else mode


def internal_mode(name: str) -> Mode:
    return "yolo" if name in ("full", "yolo") else name  # type: ignore[return-value]


def permissions_command(
    rest: str, console: Console, agent: CodingAgent, ask: Callable[[str], str] | None = None
) -> None:
    """/permissions: show the mode and offer the three, or switch straight to the one named."""
    hook = agent.permissions
    now = shown_mode(hook.mode)
    choice = rest
    if not choice and ask is not None:
        console.print(f"Permissions: {now}. Choose one for this session:")
        for number, mode in enumerate(CHOOSABLE, 1):
            mark = " (now)" if mode == now else ""
            console.print(f"  {number}. {mode}{mark}: {PERMISSION_MODES[mode]}")
        try:
            answer = ask(f"Choose 1-{len(CHOOSABLE)}, or Enter to keep {now}: ").strip()
        except EOFError:
            answer = ""
        if answer.isdigit() and 1 <= int(answer) <= len(CHOOSABLE):
            choice = CHOOSABLE[int(answer) - 1]
        elif answer in CHOOSABLE:
            choice = answer
        elif answer:
            console.print(f"No change: {clean(answer)} is not one of the choices.")
            return
        else:
            return
    if choice and choice not in CHOOSABLE:
        console.print("Use /permissions, or /permissions guarded, ask or full.")
        return
    if choice:
        hook.mode = internal_mode(choice)
        now = choice
    console.print(f"Permissions: {now}: {PERMISSION_MODES[now]}.")
    if now == "full":
        console.print(Text(FULL_WARNING, style="bold red"))
    if hook.always:
        names = ", ".join(
            sorted(
                k[len("bash:") :] if k[:4] == "bash" else k.split(":", 1)[1] for k in hook.always
            )
        )
        console.print(Text(f"Always allowed this session: {names}", style="dim"))
    console.print(
        Text(
            'For every session, set permissions = "guarded", "ask" or "full" in config.toml.',
            style="dim",
        )
    )


def handle_command(text: str, console: Console, display: ChatDisplay) -> bool:
    """Run a slash command. Return True to exit."""
    name = text.split()[0]
    if name in ("/quit", "/exit"):
        return True
    if name == "/help":
        console.print(HELP)
    elif name == "/usage":
        console.print(display.totals.footer(display.local) + display.extra())
    else:
        console.print(f"Unknown command {clean(name)}. /help lists them.")
    return False


@tools_app.command()
def doctor(
    model: ModelOption = None,
    yes: Annotated[bool, typer.Option("--yes", help="Use a paid provider without asking")] = False,
) -> None:
    """Check the endpoint, tool calling and context size of a model."""
    console = Console(highlight=False, markup=False)
    with asyncio.Runner() as runner:
        resolved = setup(runner, model)
        if resolved.paid and not yes:
            if not typer.confirm(
                f"{resolved.label} is a paid provider. This costs money. Continue?"
            ):
                raise typer.Exit(1)
        console.print(f"Checking {resolved.label}")

        def say(passed: bool | None, name: str, detail: str) -> None:
            mark, style = {True: ("✓", "green"), False: ("✗", "red"), None: ("i", "dim")}[passed]
            console.print(Text(f"{mark} {name}: {clean(detail)}", style=style))

        try:
            passed = runner.run(doctor_checks.run_checks(resolved, say))
        except ProviderError as error:
            say(False, "Request", str(error))
            passed = False
    raise typer.Exit(0 if passed else 1)


@auth_app.command("list")
def auth_list() -> None:
    """Show which providers have a key, and how it is stored. Never the key."""
    try:
        entries = keys.load()
    except keys.AuthError as error:
        stderr_console().print(Text(str(error), style="red"))
        raise typer.Exit(2) from error
    variables = first_run.KEY_VARIABLES
    for provider, variable in variables.items():
        if os.environ.get(variable):
            print(f"{provider}: from ${variable}, which wins over auth.json")
    for provider, entry in entries.items():
        if not os.environ.get(variables.get(provider, "")):
            print(f"{provider}: {keys.describe(entry)}")
    if not entries and not any(os.environ.get(v) for v in variables.values()):
        print(f"No keys. Add one with `sheru auth login PROVIDER`. File: {keys.auth_path()}")


@auth_app.command("login")
def auth_login(
    provider: str,
    env: Annotated[
        str | None, typer.Option("--env", help="Read the key from this variable when used")
    ] = None,
    command: Annotated[
        str | None, typer.Option("--command", help="Run this to print the key when used")
    ] = None,
    browser: Annotated[
        bool, typer.Option("--browser", help="OpenRouter only: sign in, which makes a key")
    ] = False,
) -> None:
    """Store a key for a provider in auth.json. With no option, asks for it, unshown."""
    if browser:
        if provider != "openrouter":
            stderr_console().print("--browser works only for openrouter")
            raise typer.Exit(2)
        try:
            value = sign_in_openrouter(print)
        except SignInError as error:
            stderr_console().print(Text(f"Sign-in did not finish: {error}", style="red"))
            raise typer.Exit(1) from error
    elif env:
        value = f"${env.lstrip('$')}"
    elif command:
        value = f"!{command}"
    else:
        value = first_run.getpass.getpass(f"Key for {provider} (not shown): ").strip()
        if not value:
            raise typer.Exit(1)
    keys.set_key(provider, value)
    print(f"Saved in {keys.auth_path()}, readable only by you.")


@auth_app.command("logout")
def auth_logout(provider: str) -> None:
    """Remove a provider's key from auth.json."""
    print(f"Removed {provider}." if keys.remove(provider) else f"No key for {provider}.")


@tools_app.command()
def models(model: ModelOption = None) -> None:
    """List configured models, and the ones the local server offers."""
    config = load_file()
    with asyncio.Runner() as runner:
        try:
            resolved = resolve(model, config)
        except ConfigError as error:
            stderr_console().print(Text(f"Configuration: {error}", style="red"))
            raise typer.Exit(2) from error
        default = (
            resolved.label if resolved.model else f"{resolved.provider_name} (its first model)"
        )
        print(f"Default: {default}")
        for name in config.get("models", {}):
            print(f"Configured: {name}")
        if isinstance(resolved.provider, OpenAICompatProvider):
            try:
                for name in runner.run(resolved.provider.list_models()):
                    print(f"On {resolved.provider_name}: {resolved.provider_name}/{name}")
            except ProviderError as error:
                stderr_console().print(f"{resolved.provider_name}: {error}")


@sessions_app.command("list")
def sessions_list(
    everywhere: Annotated[bool, typer.Option("--all", help="Not only this folder")] = False,
) -> None:
    """List recent sessions, newest first."""
    store = SessionStore()
    found = store.recent(None if everywhere else Path.cwd())
    if not found:
        print("No sessions" + ("" if everywhere else " in this folder"))
    for info in found:
        where = f"  {info.cwd}" if everywhere else ""
        print(f"{info.id}  {info.created_at[:16].replace('T', ' ')}  {info.title or ''}{where}")


@sessions_app.command("show")
def sessions_show(session_id: str) -> None:
    """Print a session's conversation."""
    store = SessionStore()
    info = store.find(session_id)
    if info is None:
        stderr_console().print(f"No single session starts with {clean(session_id)}")
        raise typer.Exit(2)
    for message in store.messages(info.id):
        if isinstance(message, UserMessage):
            print(f"> {message.text}\n")
        elif isinstance(message, AssistantMessage):
            for call in message.tool_calls:
                print(f"  [{call.name}] {json.dumps(call.arguments)[:120]}")
            if message.text:
                print(f"{message.text}\n")
    for child in store.children(info.id):
        print(f"Subagent session {child.id}: {child.title or ''}  (sheru sessions show {child.id})")


@sessions_app.command("delete")
def sessions_delete(session_id: str) -> None:
    """Delete a session and everything saved in it."""
    store = SessionStore()
    info = store.find(session_id)
    if info is None:
        stderr_console().print(f"No single session starts with {clean(session_id)}")
        raise typer.Exit(2)
    store.delete(info.id)
    print(f"Deleted {info.id}")


@mcp_app.command("list")
def mcp_list(
    check: Annotated[
        bool, typer.Option("--check/--no-check", help="Start each server and count its tools")
    ] = True,
) -> None:
    """Show the MCP servers in mcp.json, and whether each one starts."""
    from sheru_coding.mcp import PROJECT_MCP, user_file

    cwd = Path.cwd()
    trusted = is_trusted(cwd)
    try:
        servers, notes = load_servers(cwd, trusted)
        mine = set(load_servers(cwd, False)[0])
    except McpError as error:
        stderr_console().print(Text(str(error), style="red"))
        raise typer.Exit(2) from error
    for note in notes:
        print(note)
    if not servers:
        print(f"No MCP servers. Add them to {user_file()} (or {PROJECT_MCP} in a project).")
        return
    mcp = Mcp(servers, cwd)

    async def count(name: str) -> str:
        if name not in mcp.connections:
            return "disabled"
        login_state = await mcp_signed_in(servers[name])
        try:
            tools = f"{len(await mcp.connections[name].tools())} tools"
        except McpError as error:
            return f"failed: {error}"
        return f"{tools}, {login_state}" if login_state else tools

    async def check_all() -> list[str]:
        try:
            return list(await asyncio.gather(*(count(name) for name in servers)))
        finally:
            await mcp.close()

    states = asyncio.run(check_all()) if check else [""] * len(servers)
    for (name, config), state in zip(servers.items(), states, strict=True):
        where = "yours" if name in mine else "project"
        how = config.url or " ".join([config.command or "", *config.args])
        extra = ", direct" if config.exposure == "direct" else ""
        extra += ", disabled" if config.disabled else ""
        allowed = f", allows {', '.join(config.allow)}" if config.allow else ""
        print(f"{name} ({where}{extra}{allowed}): {how}")
        if state and not config.disabled:
            print(f"  {state}")
    if not mcp_on(None):
        print("MCP is off in chats: use --mcp, /mcp on, or `mcp = true` in config.toml.")


def mcp_server_named(name: str) -> ServerConfig:
    try:
        servers, _ = load_servers(Path.cwd(), is_trusted(Path.cwd()))
    except McpError as error:
        stderr_console().print(Text(str(error), style="red"))
        raise typer.Exit(2) from error
    if name not in servers:
        known = ", ".join(servers) or "none"
        stderr_console().print(f"There is no MCP server {name!r}. Configured: {known}")
        raise typer.Exit(2)
    return servers[name]


@mcp_app.command("login")
def mcp_login_command(name: str) -> None:
    """Sign in to a server in the browser (OAuth). The tokens stay on this machine."""
    config = mcp_server_named(name)
    try:
        asyncio.run(mcp_login(config))
    except McpError as error:
        stderr_console().print(Text(f"{name}: {error}", style="red"))
        raise typer.Exit(1) from error
    print(f"Signed in to {name}.")


@mcp_app.command("logout")
def mcp_logout_command(name: str) -> None:
    """Forget a server's sign-in, and ask the server to revoke it."""
    gone = asyncio.run(mcp_logout(mcp_server_named(name)))
    print(f"Signed out of {name}." if gone else f"Not signed in to {name}.")


def main() -> None:
    args = sys.argv[1:]
    if args == ["setup"]:  # the old command: setup now runs in a chat
        print(
            "Setup runs the first time you start `sheru`. In a chat, /login adds a provider, "
            "/model chooses the model and /advisor the advisor."
        )
        raise SystemExit(2)
    if args and args[0] in SUBCOMMANDS:
        tools_app(args, prog_name="sheru")
    else:
        chat_app(args, prog_name="sheru")


if __name__ == "__main__":
    main()
