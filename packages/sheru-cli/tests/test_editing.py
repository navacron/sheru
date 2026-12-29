"""The chat prompt's history and Tab completion."""

import stat

from sheru_cli.editing import Editing


def editing(tmp_path, history=None) -> Editing:
    return Editing(lambda: ["/help", "/model", "/mcp", "/new"], tmp_path, history)


def test_tab_completes_commands(tmp_path):
    assert editing(tmp_path).matches("/m") == ["/mcp", "/model"]
    assert editing(tmp_path).matches("fix") == []


def test_tab_completes_paths_after_at(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("")
    (tmp_path / "setup.cfg").write_text("")
    (tmp_path / ".env").write_text("")
    complete = editing(tmp_path)
    assert complete.matches("@s") == ["@setup.cfg", "@src/"]
    assert complete.matches("@src/m") == ["@src/main.py"]
    assert complete.matches("@") == ["@setup.cfg", "@src/"]  # hidden files only when typed
    assert complete.matches("@.e") == ["@.env"]
    assert complete.complete("@src/", 0) == "@src/main.py"
    assert complete.complete("@src/", 1) is None


def test_history_is_saved_for_the_owner_only_and_skips_pasted_blocks(tmp_path):
    path = tmp_path / "data" / "history"
    chat = editing(tmp_path, path)
    if chat.readline is None:  # no readline on this Python
        return
    chat.remember("fix the parser")
    chat.remember("fix the parser")  # recalled with Up and sent again
    chat.remember("a pasted\nblock")
    chat.remember("   ")
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    text = path.read_text()
    assert text.count("parser") == 1 and "pasted" not in text  # libedit writes a space as \\040
