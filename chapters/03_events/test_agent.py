import io

import pytest
from rich.console import Console


def test_events_tell_the_whole_story(agent, fake, call, tmp_path):
    client = fake([call("bash", command="echo hi")], "Done")
    messages, events = [], []
    agent.agent_loop(client, "m", messages, tmp_path, events.append)
    kinds = [type(e).__name__ for e in events]
    assert kinds == ["ToolStarted", "ToolFinished", *["Text"] * 4, "Finished"]
    assert events[0].command == "echo hi"
    assert events[1].output.startswith("hi")
    assert messages[-1] == {"role": "assistant", "content": "Done"}


def test_calls_are_put_back_together(agent, fake, call, tmp_path):
    client = fake([call("bash", command="echo one"), call("bash", command="echo two")], "ok")
    messages = []
    agent.agent_loop(client, "m", messages, tmp_path, lambda event: None)
    outputs = [m["content"].split()[0] for m in messages if m["role"] == "tool"]
    assert outputs == ["one", "two"]


def test_cut_off_reply_is_not_accepted(agent, fake, tmp_path):
    client = fake("half")
    whole = client._chunks
    client._chunks = lambda text, calls: list(whole(text, calls))[:-1]
    messages = []
    with pytest.raises(ConnectionError):
        agent.agent_loop(client, "m", messages, tmp_path, lambda event: None)
    assert messages == []


def test_printer_shows_output_literally(agent):
    screen = io.StringIO()
    show = agent.make_printer(Console(file=screen))
    show(agent.Text("a [bold]b[/bold]"))
    show(agent.ToolFinished("[/oops]", 0.1))
    assert "[bold]b[/bold]" in screen.getvalue()
    assert "[/oops]" in screen.getvalue()
