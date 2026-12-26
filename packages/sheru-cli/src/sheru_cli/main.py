"""The `sheru` command."""

import asyncio
import json
import os
import subprocess
import sys
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Annotated, Any

import typer
from rich.console import Console
from rich.text import Text
from sheru_agent import AgentEnd, AgentEvent, MessageAdded, TurnEnd
from sheru_ai import AssistantMessage, ImageBlock, OpenAICompatProvider, ProviderError, Usage
from sheru_coding import CodingAgent

from . import attach
from . import doctor as doctor_checks
from .config import ConfigError, Resolved, load_file, resolve, with_model
from .render import ChatDisplay, Totals, clean, stderr_console

EXIT_CODES = {"done": 0, "error": 1, "length": 3, "max_turns": 3, "cancelled": 130}
SUBCOMMANDS = {"doctor", "models"}
HELP = """\
/help     show this
/paste    attach the clipboard's image to your next message
/usage    tokens and cost so far
/quit     exit (or Ctrl+D)
To attach an image file, drop it on the terminal, or write its full path or @path.
Ctrl+C stops the current run. Press it again at an empty prompt to exit."""
COMMANDS = {"/help", "/paste", "/usage", "/quit", "/exit"}

ModelOption = Annotated[
    str | None, typer.Option("--model", "-m", help="provider/name, or a name on the local server")
]

chat_app = typer.Typer(add_completion=False, rich_markup_mode=None)
tools_app = typer.Typer(add_completion=False, rich_markup_mode=None, no_args_is_help=True)


def keep_background() -> bool:
    """Ablation 002's switch: background jobs outlive the command that started them."""
    return os.environ.get("SHERU_KEEP_BACKGROUND") == "1"


def summaries() -> bool:
    """Compaction's summarizing step, on unless SHERU_SUMMARIES=0. For ablations."""
    return os.environ.get("SHERU_SUMMARIES") != "0"


def setup(runner: asyncio.Runner, model: str | None) -> Resolved:
    """Find the model, or exit with code 2 (bad configuration) or 1 (server problem)."""
    try:
        config = load_file()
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
    max_turns: Annotated[int, typer.Option("--max-turns", min=1)] = 200,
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
    with asyncio.Runner() as runner:
        resolved = setup(runner, model)
        if print_prompt == "-":  # keeps the prompt out of the process list
            print_prompt = sys.stdin.read()
        if print_prompt is not None:
            raise typer.Exit(run_once(runner, resolved, print_prompt, json_mode, yolo, max_turns))
        run_chat(runner, resolved, message, yolo, max_turns)


def run_once(
    runner: asyncio.Runner, resolved: Resolved, prompt: str, json_mode: bool, yolo: bool, turns: int
) -> int:
    """Print and JSON modes. No one can approve anything, so whatever would ask is denied."""
    assert resolved.model is not None
    answer = ""
    usage = Usage()
    cost: float | None = 0.0  # None once any request's cost is unknown
    turn_count = 0

    async def emit(event: AgentEvent) -> None:
        nonlocal answer, turn_count, cost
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
        max_turns=turns,
        keep_background=keep_background(),
        summaries=summaries(),
    )
    try:
        end = runner.run(agent.prompt(prompt))
    except KeyboardInterrupt:
        end = AgentEnd(reason="cancelled")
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
        print(json.dumps(result), flush=True)
    else:
        if answer:
            print(answer)
        if end.reason != "done":
            stderr_console().print(
                f"Stopped: {end.reason}" + (f" ({end.error})" if end.error else "")
            )
    return EXIT_CODES[end.reason]


def run_chat(
    runner: asyncio.Runner, resolved: Resolved, first: str | None, yolo: bool, turns: int
) -> None:
    assert resolved.model is not None
    console = Console(highlight=False)
    display = ChatDisplay(console, Totals(resolved.model), local=not resolved.paid)
    agent = CodingAgent(
        resolved.provider,
        resolved.model,
        Path.cwd(),
        display.approve,
        display.emit,
        yolo=yolo,
        max_turns=turns,
        keep_background=keep_background(),
        summaries=summaries(),
    )
    console.print(
        Text(
            f"Sheru · {resolved.label} · {Path.cwd()}. /help for commands, Ctrl+D to quit.",
            style="dim",
        )
    )
    interrupted = False
    pending = first
    pasted: list[ImageBlock] = []
    while True:
        if yolo:
            console.print(Text("--yolo: every action runs without asking", style="bold red"))
        try:
            text = pending if pending is not None else input("\nyou> ")
        except EOFError:
            return
        except KeyboardInterrupt:
            if interrupted:
                return
            console.print("\n(Press Ctrl+C again to exit)")
            interrupted = True
            continue
        pending = None
        interrupted = False
        text = text.strip()
        if not text:
            continue
        if text.split()[0] == "/paste":
            pasted += paste(console, resolved.model.image_input)
            continue
        if is_command(text):
            if handle_command(text, console, display):
                return
            continue
        images = pasted + attached(text, console, resolved.model.image_input)
        pasted = []
        try:
            runner.run(agent.prompt(text, images))
        except KeyboardInterrupt:
            console.print(Text("\nStopped.", style="yellow"))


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


def handle_command(text: str, console: Console, display: ChatDisplay) -> bool:
    """Run a slash command. Return True to exit."""
    name = text.split()[0]
    if name in ("/quit", "/exit"):
        return True
    if name == "/help":
        console.print(HELP)
    elif name == "/usage":
        console.print(display.totals.footer(display.local))
    else:
        console.print(f"Unknown command {clean(name)}. /help lists them.")
    return False


@tools_app.command()
def doctor(
    model: ModelOption = None,
    yes: Annotated[bool, typer.Option("--yes", help="Use a paid provider without asking")] = False,
) -> None:
    """Check the endpoint, tool calling and context size of a model."""
    console = Console(highlight=False)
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


def main() -> None:
    args = sys.argv[1:]
    if args and args[0] in SUBCOMMANDS:
        tools_app(args, prog_name="sheru")
    else:
        chat_app(args, prog_name="sheru")


if __name__ == "__main__":
    main()
