"""Reading the terminal while the agent works.

`input()` blocks, so a chat that only calls it between runs cannot take a message typed during
one. Here a thread reads every line as it is typed. Lines typed while the agent works wait in a
queue, and the agent loop picks them up at its next turn (the `queued_messages` hook, spec 03).
An approval prompt takes the next line typed after it, so a line queued earlier is never read
as a yes or a no.

This happens only on a real terminal. With piped input, lines are read one at a time, when
wanted, as before: otherwise a script's later lines would all arrive during its first run.
"""

import sys
import threading
from collections import deque
from collections.abc import Callable

from sheru_agent import Hooks
from sheru_ai import Message, UserMessage

Read = Callable[[str], str]


class LineReader:
    def __init__(self, read: Read = input, *, live: bool | None = None) -> None:
        self.read = read
        self.live = sys.stdin.isatty() if live is None else live
        self.working = False  # True while the agent runs
        self.on_queued: Callable[[str], None] = lambda text: None
        self._lines: deque[str] = deque()
        self._answer: list[str] = []
        self._asking = False
        self._closed = False
        self._ready = threading.Condition()
        if self.live:
            threading.Thread(target=self._read_all, daemon=True).start()

    def _read_all(self) -> None:
        while True:
            try:
                line = self.read("")
            except EOFError:
                with self._ready:
                    self._closed = True
                    self._ready.notify_all()
                return
            with self._ready:
                if self._asking:
                    self._answer.append(line)
                else:
                    self._lines.append(line)
                    if self.working and line.strip():
                        self.on_queued(line)
                self._ready.notify_all()

    def _wait(self, has: Callable[[], bool]) -> bool:
        """Wait until `has()`; False if input ended first. Wakes often, so Ctrl+C works."""
        with self._ready:
            while not has():
                if self._closed:
                    return False
                self._ready.wait(timeout=0.1)
            return True

    def next(self, prompt: str) -> str:
        """The next line, for the chat prompt. Raises EOFError at the end of input."""
        if not self.live:
            with self._ready:
                if self._lines:  # kept with keep(), from an approval prompt
                    print(prompt, end="", flush=True)
                    return self._lines.popleft()
            return self.read(prompt)
        print(prompt, end="", flush=True)
        if not self._wait(lambda: bool(self._lines)):
            raise EOFError
        with self._ready:
            return self._lines.popleft()

    def ask(self, prompt: str) -> str:
        """The next line typed from now on, for an approval prompt."""
        if not self.live:
            return self.read(prompt)
        print(prompt, end="", flush=True)
        with self._ready:
            self._asking, self._answer = True, []
        try:
            if not self._wait(lambda: bool(self._answer)):
                raise EOFError
            with self._ready:
                return self._answer[0]
        finally:
            with self._ready:
                self._asking = False

    def ask_hidden(self, prompt: str) -> str:
        """Like ask, but what is typed is not shown: for a key pasted in /setup. The terminal
        stops echoing, so the line the reading thread is waiting for arrives unseen."""
        try:
            import termios

            fd = sys.stdin.fileno()
            saved = termios.tcgetattr(fd)
        except (ImportError, OSError, ValueError):  # not a terminal: nothing to hide
            return self.ask(prompt)
        quiet = termios.tcgetattr(fd)
        quiet[3] &= ~termios.ECHO
        termios.tcsetattr(fd, termios.TCSADRAIN, quiet)
        try:
            return self.ask(prompt)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, saved)
            print()

    def keep(self, text: str) -> None:
        """Put a line back, first in the queue: the agent's next turn or the chat prompt
        takes it."""
        with self._ready:
            self._lines.appendleft(text)
            self._ready.notify_all()

    def take_queued(self) -> list[str]:
        """Messages typed while the agent worked, up to the first command: commands wait
        for the chat prompt."""
        taken = []
        with self._ready:
            while self._lines and not self._lines[0].lstrip().startswith("/"):
                line = self._lines.popleft().strip()
                if line:
                    taken.append(line)
        return taken


class Queued(Hooks):
    """Gives the agent loop the messages typed while it worked."""

    def __init__(self, reader: LineReader, announce: Callable[[int], None]) -> None:
        self.reader = reader
        self.announce = announce

    async def queued_messages(self) -> list[Message]:
        texts = self.reader.take_queued()
        if texts:
            self.announce(len(texts))
        return [UserMessage(text=text) for text in texts]
