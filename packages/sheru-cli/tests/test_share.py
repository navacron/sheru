"""/copy and /export."""

import subprocess

from sheru_ai import AssistantMessage, TextBlock, ToolResultMessage, UserMessage
from sheru_cli import share


def said(text: str) -> AssistantMessage:
    return AssistantMessage(content=[TextBlock(text=text)], stop_reason="stop", model="m")


MESSAGES = [
    UserMessage(text="fix <the> bug"),
    said("Looking."),
    ToolResultMessage(call_id="1", tool_name="read", text="\n".join(f"l{i}" for i in range(30))),
    said("Fixed: use ``` fences."),
]


def test_last_answer_is_the_newest_text():
    assert share.last_answer(MESSAGES) == "Fixed: use ``` fences."
    assert share.last_answer([UserMessage(text="hi")]) is None


def test_markdown_export_keeps_fences_whole_and_results_short(tmp_path):
    path = share.export(MESSAGES, tmp_path / "s.md", "Bug")
    text = path.read_text()
    assert text.startswith("# Bug\n") and "## You\n\nfix <the> bug" in text
    assert "l11" in text and "l12" not in text and "[18 more lines]" in text


def test_html_export_escapes(tmp_path):
    text = share.export(MESSAGES, tmp_path / "s.html", "Bug").read_text()
    assert "fix &lt;the&gt; bug" in text and "<the>" not in text


def test_copy_uses_the_system_tool_or_the_terminal(monkeypatch):
    sent = []
    monkeypatch.setattr(share, "_copy_commands", lambda: [["pbcopy"]])
    monkeypatch.setattr(share.shutil, "which", lambda name: "/usr/bin/" + name)
    monkeypatch.setattr(
        share.subprocess,
        "run",
        lambda command, input, timeout: sent.append(input) or subprocess.CompletedProcess([], 0),
    )
    assert share.copy("hello") == "Copied 5 characters with pbcopy."
    assert sent == [b"hello"]
    monkeypatch.setattr(share.shutil, "which", lambda name: None)
    written = []
    assert "OSC 52" in share.copy("hi", write=written.append)
    assert written == ["\x1b]52;c;aGk=\x07"]
