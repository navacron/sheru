"""Lines typed while the agent works."""

import queue
import threading
import time

from sheru_cli.lines import LineReader, Queued


def typist() -> tuple[queue.Queue, LineReader]:
    """A reader on a pretend terminal: put a line in the queue to "type" it."""
    keys: queue.Queue = queue.Queue()

    def read(prompt: str) -> str:
        line = keys.get()
        if line is None:
            raise EOFError
        return line

    return keys, LineReader(read, live=True)


def settle() -> None:
    time.sleep(0.05)


async def test_lines_typed_while_working_are_queued_until_a_command():
    keys, reader = typist()
    announced: list[str] = []
    reader.on_queued = announced.append
    reader.working = True
    for line in ("also check the tests", "", "/usage", "and then this"):
        keys.put(line)
        settle()  # typed, not pasted: a paste would be one message
    messages = await Queued(reader, lambda n: None).queued_messages()
    assert [m.text for m in messages] == ["also check the tests"]
    assert announced == ["also check the tests", "/usage", "and then this"]
    reader.working = False
    assert reader.next("> ") == "/usage"  # the command waits for the prompt
    assert reader.next("> ") == "and then this"


def test_an_approval_takes_only_a_line_typed_after_it():
    keys, reader = typist()
    reader.working = True
    keys.put("a queued message")
    settle()
    answer: list[str] = []
    import threading

    thread = threading.Thread(target=lambda: answer.append(reader.ask("  [y/N]: ")))
    thread.start()
    settle()
    keys.put("y")
    thread.join(timeout=2)
    assert answer == ["y"]
    assert reader.take_queued() == ["a queued message"]


def test_end_of_input_ends_the_prompt():
    keys, reader = typist()
    keys.put(None)
    settle()
    try:
        reader.next("> ")
    except EOFError:
        return
    raise AssertionError("expected EOFError")


def test_piped_input_is_read_only_when_wanted():
    lines = iter(["one", "two"])
    reader = LineReader(lambda prompt: next(lines), live=False)
    reader.working = True
    assert reader.take_queued() == []
    assert reader.next("> ") == "one"


async def test_a_message_typed_at_an_approval_is_a_no_and_is_sent_next():
    from rich.console import Console
    from sheru_ai import ModelProfile
    from sheru_cli.render import ChatDisplay, Totals
    from sheru_coding import ApprovalRequest

    keys, reader = typist()
    console = Console(record=True, width=100, color_system=None, markup=False)
    display = ChatDisplay(
        console,
        Totals(ModelProfile(id="m", context_window=8192, max_output_tokens=1024)),
        local=True,
        ask=reader.ask,
    )
    display.keep = reader.keep
    request = ApprovalRequest(tool_name="bash", summary="ls | head", reason="it uses pipes")

    async def answer(line):
        # approve() blocks while it waits, on purpose, so the "typing" comes from a thread.
        threading.Timer(0.05, keys.put, [line]).start()
        return await display.approve(request)

    reply = await answer("Write a commit message instead")
    assert not reply.allow
    assert reader.take_queued() == ["Write a commit message instead"]
    assert "sent next" in console.export_text()
    assert not (await answer("n")).allow and reader.take_queued() == []
    assert (await answer("Y")).allow
    keys.put(None)


def reader_for(lines: list[str], **options) -> tuple[queue.Queue, LineReader]:
    """A reader that has `lines` waiting before it starts, as a paste does."""
    keys: queue.Queue = queue.Queue()
    for line in lines:
        keys.put(line)

    def read(prompt: str) -> str:
        line = keys.get()
        if line is None:
            raise EOFError
        return line

    return keys, LineReader(read, live=True, **options)


def test_pasted_lines_are_one_message():
    keys, reader = reader_for(["Traceback (most recent call last):", '  File "a.py"', "Error"])
    assert reader.next("> ") == 'Traceback (most recent call last):\n  File "a.py"\nError'


def test_a_line_ending_in_a_backslash_goes_on_to_the_next():
    keys, reader = reader_for(["first line\\"])
    settle()
    keys.put("second line")
    assert reader.next("> ") == "first line\nsecond line"


def test_history_keeps_messages_but_not_approval_answers():
    kept: list[str] = []
    keys, reader = reader_for([], remember=kept.append)
    keys.put("fix the parser")
    assert reader.next("> ") == "fix the parser"
    reader.working = True
    answer = []
    asking = threading.Thread(target=lambda: answer.append(reader.ask("Allow? ")))
    asking.start()
    settle()
    keys.put("y")
    asking.join(timeout=2)
    assert answer == ["y"] and kept == ["fix the parser"]


def test_a_bang_command_typed_while_working_waits_for_the_prompt():
    keys, reader = reader_for([])
    reader.working = True
    keys.put("!git status")
    settle()
    assert reader.take_queued() == []
    reader.working = False
    assert reader.next("> ") == "!git status"
