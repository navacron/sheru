"""The file tools, from docs/specs/04-coding.md."""

import os
import stat
from pathlib import Path

import pytest
from sheru_agent import ToolContext
from sheru_coding import FileState, file_tools


async def nothing(text: str) -> None:
    pass


class Files:
    def __init__(self, cwd: Path) -> None:
        self.cwd = cwd
        self.tools = {t.spec.name: t for t in file_tools(FileState())}

    async def __call__(self, name: str, **args):
        tool = self.tools[name]
        assert tool.validate(args) is None
        return await tool.run(args, ToolContext(cwd=self.cwd, call_id="c", on_update=nothing))


@pytest.fixture
def files(tmp_path: Path) -> Files:
    return Files(tmp_path)


async def test_read_from_an_offset_and_say_how_to_continue(files, tmp_path):
    (tmp_path / "a.txt").write_text("".join(f"line {n}\n" for n in range(1, 11)))
    out = await files("read", path="a.txt", offset=3, limit=2)
    assert out.text.startswith("line 3\nline 4\n")
    assert "offset=5" in out.text


async def test_read_whole_file_has_no_continuation_note(files, tmp_path):
    (tmp_path / "a.txt").write_text("one\ntwo\n")
    assert (await files("read", path="a.txt")).text == "one\ntwo\n"


async def test_read_long_lines_stops_at_the_byte_limit(files, tmp_path):
    (tmp_path / "big.txt").write_text(("x" * 999 + "\n") * 200)
    out = await files("read", path="big.txt")
    assert len(out.text) < 52_000 and "Continue with offset=" in out.text


async def test_read_missing_file_raises_for_the_loop_to_report(files):
    with pytest.raises(FileNotFoundError):
        await files("read", path="nope.txt")


async def test_read_rejects_binary(files, tmp_path):
    (tmp_path / "x.bin").write_bytes(b"\x00\x01\x02abc")
    with pytest.raises(ValueError, match="binary"):
        await files("read", path="x.bin")


@pytest.mark.parametrize(
    "data, expected",
    [
        ("héllo\n".encode("utf-16"), "héllo\n"),
        (b"\xef\xbb\xbfbom\n", "bom\n"),
        ("café\n".encode("latin-1"), "café\n"),
    ],
)
async def test_read_unusual_encodings(files, tmp_path, data, expected):
    (tmp_path / "t.txt").write_bytes(data)
    assert (await files("read", path="t.txt")).text == expected


async def test_read_folder_and_empty_file(files, tmp_path):
    (tmp_path / "empty").write_text("")
    assert (await files("read", path=".")).is_error
    assert (await files("read", path="empty")).text == "(empty file)"


async def test_write_creates_folders(files, tmp_path):
    await files("write", path="a/b/c.txt", content="hi\n")
    assert (tmp_path / "a/b/c.txt").read_text() == "hi\n"


async def test_write_keeps_crlf_and_permissions(files, tmp_path):
    path = tmp_path / "run.sh"
    path.write_bytes(b"echo 1\r\n")
    path.chmod(0o755)
    await files("write", path="run.sh", content="echo 2\n")
    assert path.read_bytes() == b"echo 2\r\n"
    assert stat.S_IMODE(path.stat().st_mode) == 0o755


async def test_edit_replaces_one_match_and_reports_a_diff(files, tmp_path):
    (tmp_path / "a.py").write_text("x = 1\ny = 2\n")
    out = await files("edit", path="a.py", old="y = 2", new="y = 3")
    assert not out.is_error
    assert (tmp_path / "a.py").read_text() == "x = 1\ny = 3\n"
    assert out.details["added"] == 1 and out.details["removed"] == 1


async def test_edit_zero_matches(files, tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n")
    out = await files("edit", path="a.py", old="z", new="w")
    assert out.is_error and "not found" in out.text


async def test_edit_several_matches_says_how_many(files, tmp_path):
    (tmp_path / "a.py").write_text("x\nx\nx\n")
    out = await files("edit", path="a.py", old="x", new="y")
    assert out.is_error and "3 times" in out.text


async def test_edit_keeps_crlf(files, tmp_path):
    (tmp_path / "a.txt").write_bytes(b"one\r\ntwo\r\n")
    await files("edit", path="a.txt", old="one\ntwo", new="1\n2")
    assert (tmp_path / "a.txt").read_bytes() == b"1\r\n2\r\n"


async def test_edit_keeps_encoding(files, tmp_path):
    (tmp_path / "a.txt").write_bytes("café\n".encode("utf-16"))
    await files("edit", path="a.txt", old="café", new="thé")
    assert (tmp_path / "a.txt").read_bytes().decode("utf-16") == "thé\n"


async def test_edit_rejects_a_file_changed_since_it_was_read(files, tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("one\n")
    await files("read", path="a.txt")
    path.write_text("two\n")
    os.utime(path, ns=(path.stat().st_atime_ns, path.stat().st_mtime_ns + 1_000_000))
    out = await files("edit", path="a.txt", old="two", new="three")
    assert out.is_error and "Read it again" in out.text
    await files("read", path="a.txt")
    assert not (await files("edit", path="a.txt", old="two", new="three")).is_error


async def test_own_edits_do_not_count_as_stale(files, tmp_path):
    (tmp_path / "a.txt").write_text("a b\n")
    await files("read", path="a.txt")
    await files("edit", path="a.txt", old="a", new="x")
    assert not (await files("edit", path="a.txt", old="b", new="y")).is_error


async def test_edit_through_a_symlink_changes_the_target(files, tmp_path):
    (tmp_path / "real.txt").write_text("a\n")
    (tmp_path / "link.txt").symlink_to(tmp_path / "real.txt")
    await files("edit", path="link.txt", old="a", new="b")
    assert (tmp_path / "link.txt").is_symlink()
    assert (tmp_path / "real.txt").read_text() == "b\n"


PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20


@pytest.mark.parametrize(
    "data, mime_type",
    [
        (PNG, "image/png"),
        (b"\xff\xd8\xff\xe0" + b"\x00" * 20, "image/jpeg"),
        (b"GIF89a" + b"\x00" * 20, "image/gif"),
        (b"RIFF\x10\x00\x00\x00WEBPVP8 " + b"\x00" * 20, "image/webp"),
    ],
)
async def test_read_returns_images_by_their_bytes(tmp_path, data, mime_type):
    (tmp_path / "picture.dat").write_bytes(data)  # the name does not decide
    out = await seeing(tmp_path)("read", path="picture.dat")
    assert not out.is_error
    assert [i.mime_type for i in out.images] == [mime_type]
    assert "picture.dat" in out.text


async def test_read_refuses_an_image_over_the_limit(tmp_path):
    (tmp_path / "big.png").write_bytes(PNG + b"\x00" * 5_000_001)
    out = await seeing(tmp_path)("read", path="big.png")
    assert out.is_error and not out.images
    assert "smaller copy" in out.text


async def test_read_tells_a_text_only_model_it_cannot_see_the_image(files, tmp_path):
    (tmp_path / "board.png").write_bytes(PNG)
    out = await files("read", path="board.png")
    assert not out.is_error and not out.images
    assert "cannot see images" in out.text


async def test_other_binary_files_are_still_rejected_when_images_are_on(tmp_path):
    (tmp_path / "x.bin").write_bytes(b"\x00\x01\x02abc")
    with pytest.raises(ValueError, match="binary"):
        await seeing(tmp_path)("read", path="x.bin")


def seeing(cwd: Path) -> Files:
    files = Files(cwd)
    files.tools = {t.spec.name: t for t in file_tools(FileState(), images=True)}
    return files
