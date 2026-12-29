"""/copy and /export: get an answer or a whole session out of the chat."""

import base64
import html
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from sheru_ai import AssistantMessage, Message, ToolResultMessage, UserMessage

RESULT_LINES = 12  # of each tool result, in an export


def copy(text: str, write: Callable[[str], None] | None = None) -> str:
    """Put `text` on the clipboard, and say how. The system's own tool first; otherwise the
    terminal's OSC 52 sequence, which many terminals honour, over SSH too."""
    for command in _copy_commands():
        if shutil.which(command[0]):
            try:
                done = subprocess.run(command, input=text.encode(), timeout=10)
            except (OSError, subprocess.TimeoutExpired):
                continue
            if done.returncode == 0:
                return f"Copied {len(text):,} characters with {command[0]}."
    (write or _write_terminal)("\x1b]52;c;" + base64.b64encode(text.encode()).decode() + "\x07")
    return f"Sent {len(text):,} characters to the terminal's clipboard (OSC 52)."


def _copy_commands() -> list[list[str]]:
    if sys.platform == "darwin":
        return [["pbcopy"]]
    commands = [["wl-copy"], ["xclip", "-selection", "clipboard"]]
    if "microsoft" in os.uname().release.lower():  # WSL: Windows' own clipboard
        commands.insert(0, ["clip.exe"])
    return commands


def _write_terminal(sequence: str) -> None:
    sys.stdout.write(sequence)
    sys.stdout.flush()


def last_answer(messages: list[Message]) -> str | None:
    for message in reversed(messages):
        if isinstance(message, AssistantMessage) and message.text.strip():
            return message.text
    return None


def _short(text: str) -> str:
    lines = text.rstrip().splitlines()
    if len(lines) <= RESULT_LINES:
        return "\n".join(lines)
    return "\n".join(lines[:RESULT_LINES] + [f"[{len(lines) - RESULT_LINES} more lines]"])


def _fence(text: str) -> str:
    """A code fence longer than any run of backticks inside, so nothing ends it early."""
    ticks = "```"
    while ticks in text:
        ticks += "`"
    return f"{ticks}\n{text}\n{ticks}"


def markdown(messages: list[Message], title: str) -> str:
    parts = [f"# {title}"]
    for message in messages:
        if isinstance(message, UserMessage):
            parts.append("## You\n\n" + message.text)
        elif isinstance(message, AssistantMessage):
            body = [message.text] if message.text.strip() else []
            for call in message.tool_calls:
                body.append(f"**{call.name}** " + _fence(json.dumps(call.arguments, indent=1)))
            if body:
                parts.append("## Sheru\n\n" + "\n\n".join(body))
        elif isinstance(message, ToolResultMessage):
            parts.append(_fence(_short(message.text)))
    return "\n\n".join(parts) + "\n"


STYLE = (
    "body{font:15px/1.5 system-ui,sans-serif;max-width:52rem;margin:2rem auto;padding:0 1rem}"
    "h2{font-size:1rem;margin-top:2rem}.you{border-left:3px solid #4a7;padding-left:.8rem}"
    "pre{background:#f4f4f4;padding:.6rem;overflow-x:auto;white-space:pre-wrap}"
)


def to_html(messages: list[Message], title: str) -> str:
    parts = [
        f"<!doctype html><meta charset=utf-8><title>{html.escape(title)}</title>",
        f"<style>{STYLE}</style><h1>{html.escape(title)}</h1>",
    ]
    for message in messages:
        if isinstance(message, UserMessage):
            parts.append(f"<h2>You</h2><div class=you><pre>{html.escape(message.text)}</pre></div>")
        elif isinstance(message, AssistantMessage):
            if message.text.strip() or message.tool_calls:
                parts.append("<h2>Sheru</h2>")
            if message.text.strip():
                parts.append(f"<pre>{html.escape(message.text)}</pre>")
            for call in message.tool_calls:
                arguments = html.escape(json.dumps(call.arguments, indent=1))
                parts.append(f"<p><b>{html.escape(call.name)}</b></p><pre>{arguments}</pre>")
        elif isinstance(message, ToolResultMessage):
            parts.append(f"<pre>{html.escape(_short(message.text))}</pre>")
    return "\n".join(parts) + "\n"


def export(messages: list[Message], path: Path, title: str) -> Path:
    """Write the session to `path`: HTML if it ends in .html, Markdown otherwise."""
    text = (
        to_html(messages, title) if path.suffix in (".html", ".htm") else markdown(messages, title)
    )
    path.write_text(text, encoding="utf-8")
    return path
