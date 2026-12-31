"""Turn agent events into terminal output. No agent logic lives here."""

import json
import re
import sys
from collections.abc import Callable

from rich.console import Console
from rich.text import Text
from sheru_agent import (
    AgentEnd,
    AgentEvent,
    ModelDelta,
    Notice,
    ToolEnd,
    ToolStart,
    ToolUpdate,
    TurnEnd,
)
from sheru_ai import ModelProfile, TextDelta, ThinkingDelta, ToolCall, Usage
from sheru_coding import ApprovalReply, ApprovalRequest

# Escape sequences and control characters, except newline and tab. Model and tool output must not
# be able to move the cursor or rewrite the screen.
CONTROL = re.compile(
    r"\x1b(\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(\x07|\x1b\\)|.)|[\x00-\x08\x0b-\x1f\x7f]"
)
PREVIEW_LINES = 3


def clean(text: str) -> str:
    return CONTROL.sub("", text)


def describe(call: ToolCall) -> str:
    """One line per tool call, such as `edit src/app.py`."""
    args = call.arguments
    match call.name:
        case "bash":
            return f"$ {args.get('command', '')}"
        case "read" | "write" | "edit":
            return f"{call.name} {args.get('path', '')}"
        case "task":
            prompt = " ".join(str(args.get("prompt", "")).split())
            return f"task {args.get('agent', '')}: {prompt[:100]}"
        case "todo":
            items = args.get("items")
            if not isinstance(items, list):  # shown before the arguments are checked
                items = []
            done = sum(isinstance(i, dict) and i.get("status") == "done" for i in items)
            current = next(
                (
                    i.get("step", "")
                    for i in items
                    if isinstance(i, dict) and i.get("status") == "in_progress"
                ),
                "",
            )
            now = f": {' '.join(str(current).split())[:80]}" if current else ""
            return f"todo {done} of {len(items)} done{now}"
        case "mcp":
            match args.get("action"):
                case "search":
                    where = f" in {args['server']}" if args.get("server") else ""
                    return f"mcp search{where}: {args.get('query', '')}"
                case "describe":
                    return f"mcp describe {args.get('server', '')}/{args.get('tool', '')}"
            shown = json.dumps(args.get("arguments") or {})
            shown = shown if len(shown) <= 100 else shown[:97] + "..."
            return f"mcp {args.get('server', '')}/{args.get('tool', '')} {shown}"
    return f"{call.name} {args}"


class Totals:
    """Usage across a whole chat."""

    def __init__(self, model: ModelProfile, label: str | None = None) -> None:
        self.model = model
        self.label = label or model.id  # provider/model, so you can see which server it is
        self.usage = Usage()
        self.cost: float | None = 0.0
        self.context = 0  # size of the conversation at the last request

    def add(self, used: Usage) -> None:
        self.usage.input_tokens += used.input_tokens
        self.usage.cache_read_tokens += used.cache_read_tokens
        self.usage.cache_write_tokens += used.cache_write_tokens
        self.usage.output_tokens += used.output_tokens
        cost = used.cost_usd if used.cost_usd is not None else self.model.cost(used)
        self.cost = None if cost is None or self.cost is None else self.cost + cost
        self.context = used.total_input + used.output_tokens

    def footer(self, local: bool) -> str:
        u = self.usage
        price = "local" if local else "cost unknown" if self.cost is None else f"${self.cost:.4f}"
        share = 100 * self.context / self.model.context_window
        return (
            f"{self.label} · context {self.context:,} ({share:.0f}%) · "
            f"in {u.input_tokens + u.cache_write_tokens:,} · cached {u.cache_read_tokens:,} · "
            f"out {u.output_tokens:,} · {price}"
        )


class ChatDisplay:
    def __init__(
        self,
        console: Console,
        totals: Totals,
        local: bool,
        ask: Callable[[str], str] = input,
    ) -> None:
        self.console = console
        self.ask = ask  # reads the answer to an approval prompt
        self.totals = totals
        self.local = local
        self._tasks: set[str] = set()  # task calls, whose updates are a subagent's steps
        self.extra: Callable[[], str] = lambda: ""  # more for the footer, such as the advisor's
        # What to say after an error, such as where a missing model is. None: nothing.
        self.hint: Callable[[str], str | None] = lambda error: None
        # Text typed at an approval prompt that is not an answer: a message, kept for later.
        self.keep: Callable[[str], None] = lambda text: None
        self._in_text = False
        self._in_thinking = False

    def note(self, text: str) -> None:
        """A dim line of its own, even in the middle of streamed text."""
        self._end_line()
        self.console.print(Text(text, style="dim"))

    def _end_line(self) -> None:
        if self._in_text or self._in_thinking:
            self.console.print()
        self._in_text = self._in_thinking = False

    async def emit(self, event: AgentEvent) -> None:
        match event:
            case ModelDelta(delta=TextDelta(text=text)):
                if self._in_thinking:
                    self._end_line()
                self._in_text = True
                self.console.print(Text(clean(text)), end="")
            case ModelDelta(delta=ThinkingDelta(text=text)):
                if self._in_text:
                    self._end_line()
                self._in_thinking = True
                self.console.print(Text(clean(text), style="dim italic"), end="")
            case ToolStart(call=call):
                self._end_line()
                self.console.print(Text("▸ " + clean(describe(call)), style="bold cyan"))
                if call.name == "task":
                    self._tasks.add(call.id)
            case ToolUpdate(call_id=call_id, text=text) if call_id in self._tasks:
                # A subagent's steps, one line each, so a long task does not look stuck.
                for line in clean(text).splitlines():
                    self.console.print(Text("    · " + line[:160], style="dim"))
            case ToolEnd(output=output):
                diff = output.details.get("diff")
                if diff:
                    self._show_diff(diff)
                style = "red" if output.is_error else "dim"
                lines = clean(output.text).strip("\n").splitlines()
                for line in lines[:PREVIEW_LINES]:
                    self.console.print(Text("  " + line[:200], style=style))
                if len(lines) > PREVIEW_LINES:
                    self.console.print(
                        Text(f"  … {len(lines) - PREVIEW_LINES} more lines", style="dim")
                    )
            case TurnEnd(usage=used):
                self.totals.add(used)
            case Notice(text=text):
                self._end_line()
                self.console.print(Text(clean(text), style="dim yellow"))
            case AgentEnd(reason=reason, error=error):
                self._end_line()
                if reason == "max_turns":
                    message = (
                        "Stopped at the turn limit. Type continue to go on; "
                        "--max-turns N sets the limit."
                    )
                    self.console.print(Text(message, style="yellow"))
                elif reason != "done":
                    message = f"Stopped: {reason}" + (f" ({clean(error)})" if error else "")
                    self.console.print(Text(message, style="yellow"))
                    if error and (hint := self.hint(error)):
                        self.console.print(Text(clean(hint), style="yellow"))
                footer = self.totals.footer(self.local) + self.extra()
                self.console.print(Text(footer, style="dim"))

    def _show_diff(self, diff: str) -> None:
        for line in clean(diff).splitlines()[2:]:  # skip the ---/+++ header
            style = "green" if line.startswith("+") else "red" if line.startswith("-") else "dim"
            self.console.print(Text("  " + line, style=style))

    async def approve(self, request: ApprovalRequest) -> ApprovalReply:
        """Ask on the terminal. The default is no."""
        self._end_line()
        self.console.print(
            Text(f"Allow {request.tool_name}? It asks because {request.reason}.", style="yellow")
        )
        self.console.print(Text("  " + clean(request.summary), style="bold"))
        choices = (
            f"[y] once, [a] always ({request.remember_label or 'this'}, this session), [N] no"
            if request.remember_key
            else "[y] yes, [N] no"
        )
        try:
            # Blocking on purpose: nothing else should happen while the user decides.
            answer_text = self.ask(f"  {choices}: ").strip()
            answer = answer_text.lower()
        except EOFError:
            answer = ""
        if answer in ("a", "always") and request.remember_key:
            return ApprovalReply(allow=True, remember_for_session=True)
        if answer not in ANSWERS:
            # Most likely a message typed as the question appeared. It is a no, as any other
            # answer is, but the text is not thrown away: it is sent next.
            self.keep(answer_text)
            later = "runs at the prompt" if answer.startswith("/") else "is sent next"
            self.console.print(Text(f"  Taken as no. Your {kind(answer)} {later}.", style="dim"))
        return ApprovalReply(allow=answer in ("y", "yes"))


def kind(text: str) -> str:
    return "command" if text.startswith("/") else "message"


ANSWERS = ("", "y", "yes", "a", "always", "n", "no")


def stderr_console() -> Console:
    return Console(file=sys.stderr, highlight=False, markup=False)


# Sheru means lion: a cub like docs/images/sheru.png, as pixel art. Each text cell holds two
# pixels, one above the other: "▀" in the top pixel's colour on the bottom pixel's colour.
LION_PIXELS = (
    "..OOOO....MM....OOOO..",
    ".OPPPPO.MMMMMM.OPPPPO.",
    ".OPPPFOMMDMMDMMOFPPPO.",
    "..OOOMMMMMMMMMMMMOOO..",
    "..DMMMFFFFFFFFFFMMMD..",
    ".DMMFFFFFFFFFFFFFFMMD.",
    ".DMFFFWEFFFFFFWEFFFMD.",
    ".DMFFFEEFFFFFFEEFFFMD.",
    ".DMFFFEEFFFFFFEEFFFMD.",
    ".DMFFFFFFNNNNFFFFFFMD.",
    ".DMMFFFLLLNNLLLFFFMMD.",
    ".DMMMFFLRLLLLRLFFMMMD.",
    "..DMMMFLLRTTRLLFMMMD..",
    "...DMMMFFLLLLFFMMMD...",
    "....DDMMMMMMMMMMDD....",
    ".....DDDDDDDDDDDD.....",
)
LION_COLORS = {
    "O": "#e68227",  # the ears' rim
    "P": "#eda08c",  # inside the ears
    "M": "#c8681e",  # mane
    "D": "#8a4214",  # the mane's darker edge
    "F": "#fcc068",  # face
    "L": "#fde4b8",  # muzzle and chest
    "E": "#241208",  # eyes
    "W": "#ffffff",  # the light in each eye
    "N": "#5a2e1e",  # nose
    "R": "#a23929",  # mouth
    "T": "#e7715b",  # tongue
}


def lion() -> list[Text]:
    """The lion's lines, two pixel rows per line of text."""
    rows = []
    for top, bottom in zip(LION_PIXELS[::2], LION_PIXELS[1::2], strict=True):
        line = Text()
        for upper, lower in zip(top, bottom, strict=True):
            fg, bg = LION_COLORS.get(upper), LION_COLORS.get(lower)
            if fg and bg:
                line.append("▀", style=f"{fg} on {bg}")
            elif fg:
                line.append("▀", style=fg)
            elif bg:
                line.append("▄", style=bg)
            else:
                line.append(" ")
        rows.append(line)
    return rows


def banner(version: str, model: str, folder: str, note: str, color: bool = True) -> Text:
    """The chat's opening lines: the lion, with what Sheru is running beside it. Without
    colour the pixels would be a shapeless block, so only the text is shown."""
    art = lion() if color else []
    beside = [
        Text.assemble(("Sheru", "bold"), (f" {version}", "dim")),
        Text(model),
        Text(folder, style="dim"),
        Text(note, style="dim"),
    ]
    if not art:
        return Text("\n").join(beside)
    first = (len(art) - len(beside)) // 2
    lines = Text()
    for index, row in enumerate(art):
        if index:
            lines.append("\n")
        lines.append_text(row)
        if first <= index < first + len(beside):
            lines.append("  ")
            lines.append_text(beside[index - first])
    return lines
