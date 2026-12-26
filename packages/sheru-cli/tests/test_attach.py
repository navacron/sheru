"""Images attached in chat: dropped paths and the clipboard."""

import pytest
from sheru_ai import FakeProvider, ModelProfile, reply
from sheru_cli import attach, main
from sheru_cli.config import Resolved
from typer.testing import CliRunner

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
SEES = ModelProfile(id="fake", context_window=32_768, max_output_tokens=100, image_input=True)


def test_dropped_paths_are_found_with_spaces_quotes_and_at(tmp_path):
    (tmp_path / "My Shot.png").write_bytes(PNG)
    (tmp_path / "b.png").write_bytes(PNG)
    (tmp_path / "notes.txt").write_text("not an image")
    spaced = str(tmp_path / "My Shot.png").replace(" ", "\\ ")
    text = f"why? {spaced} and '{tmp_path / 'b.png'}', also {tmp_path / 'notes.txt'}"
    assert attach.image_paths(text, tmp_path) == [tmp_path / "My Shot.png", tmp_path / "b.png"]
    assert attach.image_paths("look at @b.png.", tmp_path) == [tmp_path / "b.png"]


def test_a_bare_file_name_is_only_a_mention(tmp_path):
    (tmp_path / "b.png").write_bytes(PNG)
    assert attach.image_paths("is b.png used anywhere?", tmp_path) == []


def test_applescript_clipboard_output_is_decoded():
    out = "«data PNGf".encode() + PNG.hex().upper().encode() + "»\n".encode()
    assert attach.parse_applescript_data(out) == PNG
    with pytest.raises(ValueError, match="no image"):
        attach.parse_applescript_data(b"")


def chat(monkeypatch, tmp_path, model: ModelProfile, typed: str) -> tuple[FakeProvider, str]:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SHERU_CONFIG", str(tmp_path / "none.toml"))
    provider = FakeProvider(reply("I see it."))
    monkeypatch.setattr(
        main, "setup", lambda runner, m, trusted=False: Resolved("fake", provider, model, False)
    )
    result = CliRunner().invoke(main.chat_app, [], input=typed)
    assert result.exit_code == 0, result.output
    return provider, result.output


def test_a_message_starting_with_a_dropped_path_is_sent_with_the_image(monkeypatch, tmp_path):
    (tmp_path / "shot.png").write_bytes(PNG)
    provider, output = chat(monkeypatch, tmp_path, SEES, f"{tmp_path / 'shot.png'} what is this?\n")
    sent = provider.requests[0].messages[0]
    assert sent.text.endswith("what is this?") and len(sent.images) == 1
    assert "Attached shot.png" in output


def test_a_model_that_cannot_see_gets_no_image_and_you_are_told(monkeypatch, tmp_path):
    (tmp_path / "shot.png").write_bytes(PNG)
    blind = SEES.model_copy(update={"image_input": False})
    provider, output = chat(monkeypatch, tmp_path, blind, f"look {tmp_path / 'shot.png'}\n")
    assert provider.requests[0].messages[0].images == []
    assert "cannot see images" in output


def test_paste_attaches_to_the_next_message_only(monkeypatch, tmp_path):
    monkeypatch.setattr(attach, "_read_clipboard", lambda: PNG)
    provider, output = chat(monkeypatch, tmp_path, SEES, "/paste\nwhat is this?\n")
    assert len(provider.requests[0].messages[0].images) == 1
    assert "clipboard image" in output


def test_unknown_slash_words_are_still_commands(monkeypatch, tmp_path):
    provider, output = chat(monkeypatch, tmp_path, SEES, "/nonsense\n")
    assert provider.requests == [] and "Unknown command" in output
