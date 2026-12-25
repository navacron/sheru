"""The `read`, `write` and `edit` tools."""

import base64
import difflib
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import BaseModel, Field
from sheru_agent import FunctionTool, ToolContext, ToolOutput
from sheru_ai import ImageBlock, ImageType

from .output import MAX_BYTES, MAX_LINES

BOMS = [("utf-8-sig", b"\xef\xbb\xbf"), ("utf-16", b"\xff\xfe"), ("utf-16", b"\xfe\xff")]
MAX_IMAGE_BYTES = 5_000_000  # Claude takes 10 MB of base64, which is 7.5 MB of file


@dataclass
class FileState:
    """When the agent last read or wrote each file, to catch changes made behind its back."""

    seen: dict[Path, int] = field(default_factory=dict)

    def record(self, path: Path) -> None:
        self.seen[path] = path.stat().st_mtime_ns

    def changed_since_seen(self, path: Path) -> bool:
        return path in self.seen and path.exists() and path.stat().st_mtime_ns != self.seen[path]


def resolve(ctx: ToolContext, path: str) -> Path:
    return (ctx.cwd / Path(path).expanduser()).resolve()


def decode(data: bytes) -> tuple[str, str]:
    """Return the text and the encoding to write it back with."""
    for encoding, bom in BOMS:
        if data.startswith(bom):
            return data.decode(encoding), encoding
    try:
        return data.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return data.decode("latin-1"), "latin-1"


def is_binary(data: bytes) -> bool:
    return not any(data.startswith(bom) for _, bom in BOMS) and b"\0" in data[:8192]


def image_type(data: bytes) -> ImageType | None:
    """Recognize the image formats models accept by their first bytes, not the file name."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def load_image(path: Path) -> ImageBlock:
    """Load an image file to attach to a message. Raises ValueError saying what is wrong."""
    data = path.read_bytes()
    mime_type = image_type(data)
    if mime_type is None:
        raise ValueError(f"{path.name} is not a PNG, JPEG, GIF or WebP image")
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError(f"{path.name} is over {MAX_IMAGE_BYTES // 1_000_000} MB")
    return ImageBlock(mime_type=mime_type, data=base64.b64encode(data).decode())


def read_image(
    path: Path, data: bytes, mime_type: ImageType, model_sees_images: bool
) -> ToolOutput:
    about = f"{path} [{mime_type}, {len(data) // 1000} KB]"
    if not model_sees_images:
        return ToolOutput(
            text=f"{about} is an image, and this model cannot see images. "
            "Find another way to learn what it shows, or tell the user."
        )
    if len(data) > MAX_IMAGE_BYTES:
        return ToolOutput(
            text=f"{about} is over {MAX_IMAGE_BYTES // 1_000_000} MB. "
            "Make a smaller copy with a command, then read that.",
            is_error=True,
        )
    image = ImageBlock(mime_type=mime_type, data=base64.b64encode(data).decode())
    return ToolOutput(text=f"Image {about}", images=[image])


def load(path: Path) -> tuple[str, str]:
    data = path.read_bytes()
    if is_binary(data):
        raise ValueError(f"{path} looks like a binary file, so it was not read")
    return decode(data)


def save(path: Path, text: str, encoding: str) -> None:
    """Replace `path` in one step, so a crash never leaves half a file. Keeps its permissions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = path.stat().st_mode if path.exists() else None
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(text.encode(encoding))
        if mode is not None:
            os.chmod(temp, mode)
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise


def stale(path: Path) -> ToolOutput:
    return ToolOutput(
        text=f"{path} changed on disk since you last read it. Read it again first.", is_error=True
    )


class ReadArgs(BaseModel):
    path: str
    offset: int = Field(1, ge=1, description="First line to read, from 1")
    limit: int = Field(MAX_LINES, ge=1, description="Most lines to read")


class WriteArgs(BaseModel):
    path: str
    content: str


class EditArgs(BaseModel):
    path: str
    old: str = Field(description="Exact text to replace. Must occur exactly once")
    new: str


def file_tools(state: FileState | None = None, *, images: bool = False) -> list[FunctionTool]:
    """`images`: whether the model can see images, so `read` can return them."""
    state = state or FileState()

    async def read(args: ReadArgs, ctx: ToolContext) -> ToolOutput:
        path = resolve(ctx, args.path)
        if path.is_dir():
            return ToolOutput(text=f"{path} is a folder. Use `ls` to list it.", is_error=True)
        data = path.read_bytes()
        if mime_type := image_type(data):
            return read_image(path, data, mime_type, images)
        if is_binary(data):
            raise ValueError(f"{path} looks like a binary file, so it was not read")
        text, _ = decode(data)
        state.record(path)
        lines = text.splitlines(keepends=True)
        if not lines:
            return ToolOutput(text="(empty file)")
        start = args.offset - 1
        if start >= len(lines):
            return ToolOutput(text=f"The file has only {len(lines)} lines.", is_error=True)
        shown: list[str] = []
        size = 0
        for line in lines[start : start + args.limit]:
            size += len(line.encode())
            if size > MAX_BYTES and shown:
                break
            shown.append(line)
        end = start + len(shown)
        body = "".join(shown)
        if end < len(lines):
            body += f"\n[Lines {start + 1}-{end} of {len(lines)}. Continue with offset={end + 1}]"
        return ToolOutput(text=body)

    async def write(args: WriteArgs, ctx: ToolContext) -> ToolOutput:
        path = resolve(ctx, args.path)
        if state.changed_since_seen(path):
            return stale(path)
        content, encoding = args.content, "utf-8"
        if path.exists():
            old, encoding = load(path)
            if "\r\n" in old:
                content = content.replace("\r\n", "\n").replace("\n", "\r\n")
        save(path, content, encoding)
        state.record(path)
        return ToolOutput(text=f"Wrote {len(content.splitlines())} lines to {args.path}")

    async def edit(args: EditArgs, ctx: ToolContext) -> ToolOutput:
        path = resolve(ctx, args.path)
        if not args.old:
            return ToolOutput(
                text="`old` must not be empty. Use write to create a file.", is_error=True
            )
        if state.changed_since_seen(path):
            return stale(path)
        original, encoding = load(path)
        crlf = "\r\n" in original
        text = original.replace("\r\n", "\n")
        old, new = args.old.replace("\r\n", "\n"), args.new.replace("\r\n", "\n")
        count = text.count(old)
        if count != 1:
            problem = "was not found" if count == 0 else f"was found {count} times"
            hint = (
                "Read the file and copy the text exactly" if count == 0 else "Include more context"
            )
            return ToolOutput(text=f"`old` {problem} in {args.path}. {hint}.", is_error=True)
        updated = text.replace(old, new, 1)
        save(path, updated.replace("\n", "\r\n") if crlf else updated, encoding)
        state.record(path)
        diff = "".join(
            difflib.unified_diff(
                text.splitlines(keepends=True), updated.splitlines(keepends=True), n=2
            )
        )
        added = sum(1 for d in diff.splitlines() if d.startswith("+") and not d.startswith("+++"))
        removed = sum(1 for d in diff.splitlines() if d.startswith("-") and not d.startswith("---"))
        return ToolOutput(
            text=f"Edited {args.path}",
            details={"diff": diff, "added": added, "removed": removed},
        )

    return [
        FunctionTool(
            "read",
            "Read a text file, up to 2,000 lines at a time."
            + (" PNG, JPEG, GIF and WebP files are shown as images." if images else ""),
            ReadArgs,
            read,
            sequential=False,
        ),
        FunctionTool("write", "Create or replace a file.", WriteArgs, write),
        FunctionTool("edit", "Replace one exact piece of text in a file.", EditArgs, edit),
    ]
