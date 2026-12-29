"""Line editing for the chat prompt, with Python's own `readline`: nothing more to install.

Importing `readline` gives `input()` the arrow keys, Ctrl+A and Ctrl+E and the rest. On macOS
it is usually libedit, and on Linux GNU readline; both work in the thread that reads the chat's
lines (lines.py). This module adds history kept between chats and Tab completion: commands
after `/`, paths after `@`. Only chat messages enter the history, never an approval answer or
a key typed in /setup, since the history is a file.
"""

import os
from collections.abc import Callable, Iterable
from pathlib import Path

HISTORY = Path("~/.local/share/sheru/history")
KEEP = 1_000  # lines of history


class Editing:
    def __init__(
        self,
        commands: Callable[[], Iterable[str]],
        cwd: Path,
        history: Path | None = HISTORY,
    ) -> None:
        self.commands = commands
        self.cwd = cwd
        self.history = history.expanduser() if history else None
        try:
            import readline
        except ImportError:  # Windows outside WSL: plain lines
            self.readline = None
            return
        self.readline = readline
        readline.set_auto_history(False)  # chosen per line, in remember()
        readline.set_completer(self.complete)
        readline.set_completer_delims(" \t\n")
        if "libedit" in (readline.__doc__ or ""):
            readline.parse_and_bind("bind ^I rl_complete")
        else:
            readline.parse_and_bind("tab: complete")
        if self.history and self.history.is_file():
            try:
                readline.read_history_file(self.history)
            except OSError:
                pass
        readline.set_history_length(KEEP)

    def remember(self, line: str) -> None:
        """Add a chat message to the history, and save it. One-line messages only: a pasted
        block would come back as one long line."""
        if self.readline is None or not line.strip() or "\n" in line:
            return
        last = self.readline.get_current_history_length()
        if last and self.readline.get_history_item(last) == line:
            return  # a message recalled with Up and sent again is kept once, as shells do
        self.readline.add_history(line)
        if self.history is None:
            return
        try:
            self.history.parent.mkdir(parents=True, exist_ok=True)
            # Owner-only, like the sessions: a message can hold something private.
            os.close(os.open(self.history, os.O_WRONLY | os.O_CREAT, 0o600))
            self.readline.write_history_file(self.history)
        except OSError:
            pass

    def complete(self, text: str, state: int) -> str | None:
        """readline asks for match 0, 1, 2 ... until it gets None."""
        matches = self.matches(text)
        return matches[state] if state < len(matches) else None

    def matches(self, text: str) -> list[str]:
        if text.startswith("/"):
            return sorted(name for name in self.commands() if name.startswith(text))
        if text.startswith("@"):
            return ["@" + path for path in self.paths(text[1:])]
        return []

    def paths(self, typed: str) -> list[str]:
        """Files and folders whose path starts with `typed`, relative to the project."""
        folder, _, start = typed.rpartition("/")
        base = (self.cwd / folder).expanduser() if folder else self.cwd
        try:
            entries = sorted(base.iterdir())
        except OSError:
            return []
        found = []
        for entry in entries:
            if not entry.name.startswith(start) or (entry.name.startswith(".") and not start):
                continue
            path = f"{folder}/{entry.name}" if folder else entry.name
            found.append(path + "/" if entry.is_dir() else path)
        return found
