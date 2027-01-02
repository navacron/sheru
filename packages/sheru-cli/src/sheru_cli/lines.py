"""Reading the terminal while the agent works.

`input()` blocks, so a chat that only calls it between runs cannot take a message typed during
one. Here a thread reads every line as it is typed. Lines typed while the agent works wait in a
queue, and the agent loop picks them up at its next turn (the `queued_messages` hook, spec 03).
An approval prompt takes the next line typed after it, so a line queued earlier is never read
as a yes or a no.

Lines that arrive together, as a paste does, become one message, and so does a line ending
in a backslash with the next one. Otherwise a pasted traceback would be sent one line at a time.
A paste is sent when Enter is pressed after it, not when it stops arriving: copied text often
ends without a newline, and its last line would otherwise stay on the terminal unsent, to join
whatever is typed next, such as the answer to a question.

This happens only on a real terminal. With piped input, lines are read one at a time, when
wanted, as before: otherwise a script's later lines would all arrive during its first run.
"""

import sys
import threading
import time
from collections import deque
from collections.abc import Callable

from sheru_agent import Hooks
from sheru_ai import Message, UserMessage

Read = Callable[[str], str]
PASTE_GAP = 0.03  # seconds: a line that follows the last this quickly was pasted, not typed


class LineReader:
    """Pastes are found by timing alone. Asking the terminal whether more input is waiting
    would do, but on macOS that makes it show the rest of a paste a second time."""

    def __init__(
        self,
        read: Read = input,
        *,
        live: bool | None = None,
        remember: Callable[[str], None] = lambda line: None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.read = read
        self.remember = remember  # the chat's history: messages only, never answers
        self.clock = clock
        self.live = sys.stdin.isatty() if live is None else live
        self.working = False  # True while the agent runs
        self.on_queued: Callable[[str], None] = lambda text: None
        self._lines: deque[str] = deque()
        self._answer: list[str] = []
        self._asking = False
        self._closed = False
        self._open: str | None = None  # a message that more pasted lines may still join
        self._pasted = False  # the open message is a paste, which waits for Enter
        self._last = 0.0  # when its last line arrived
        self._ready = threading.Condition()
        if self.live:
            threading.Thread(target=self._read_all, daemon=True).start()

    def _read_all(self) -> None:
        while True:
            try:
                line = self.read("")
            except EOFError:
                with self._ready:
                    self._settle(force=True)
                    self._closed = True
                    self._ready.notify_all()
                return
            with self._ready:
                now = self.clock()
                if self._open is not None and (
                    self._open.endswith("\\") or now - self._last < PASTE_GAP
                ):
                    if now - self._last < PASTE_GAP:
                        self._pasted = True
                    joined = self._open[:-1] if self._open.endswith("\\") else self._open
                    self._open = joined + "\n" + line
                elif self._open is not None and self._pasted:
                    # Enter after a paste: this line is its last one, left unfinished, or empty.
                    self._open = self._open + "\n" + line if line else self._open
                    self._settle(force=True)
                else:
                    self._settle(force=True)
                    self._open = line
                self._last = now
                self._ready.notify_all()

    def _settle(self, force: bool = False) -> None:
        """Hand over the open message once no line has joined it for PASTE_GAP. A line
        ending in a backslash stays open for the next one. Call with the lock held."""
        if self._open is None:
            return
        if not force and (
            self._open.endswith("\\") or self._pasted or self.clock() - self._last < PASTE_GAP
        ):
            return
        line, self._open, self._pasted = self._open, None, False
        if self._asking:
            self._answer.append(line)
        else:
            self.remember(line)
            self._lines.append(line)
            if self.working and line.strip():
                self.on_queued(line)

    def _wait(self, has: Callable[[], bool]) -> bool:
        """Wait until `has()`; False if input ended first. Wakes often, so Ctrl+C works."""
        with self._ready:
            while True:
                self._settle()
                if has():
                    return True
                if self._closed:
                    return False
                self._ready.wait(timeout=PASTE_GAP)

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
            self._settle(force=True)  # a line typed before the question is not its answer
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
        """Messages typed while the agent worked, up to the first command: commands, and
        `!` commands, wait for the chat prompt."""
        taken = []
        with self._ready:
            self._settle()
            while self._lines and not self._lines[0].lstrip().startswith(("/", "!")):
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
