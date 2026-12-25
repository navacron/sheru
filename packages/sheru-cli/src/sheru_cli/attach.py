"""Images attached to chat messages: dropped file paths and the clipboard.

A terminal cannot paste a picture into a program; it only sends text. Dropping a file on most
terminals types its path, so a message can name an image by its full path. `/paste` reads an
image from the clipboard with the operating system's own tool.
"""

import base64
import binascii
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from sheru_ai import ImageBlock
from sheru_coding import MAX_IMAGE_BYTES, image_type, load_image


def image_paths(text: str, cwd: Path) -> list[Path]:
    """Paths to image files named in a message, as a terminal types them for a dropped file.

    Only full paths (`/...`, `~/...`) and `@`-prefixed paths count. A bare `shot.png` is often
    just a mention, and attaching it would show the model a file it was not asked to look at.
    """
    try:
        words = shlex.split(text)  # undoes the quotes and backslashes terminals add for spaces
    except ValueError:
        words = text.split()
    found: list[Path] = []
    for word in words:
        word = word.rstrip(".,;:!?)")
        if word.startswith("@"):
            candidate = cwd / Path(word[1:]).expanduser()
        elif word.startswith(("/", "~")):
            candidate = Path(word).expanduser()
        else:
            continue
        if candidate.is_file() and _looks_like_image(candidate) and candidate not in found:
            found.append(candidate)
    return found


def _looks_like_image(path: Path) -> bool:
    try:
        with path.open("rb") as file:
            return image_type(file.read(16)) is not None
    except OSError:
        return False


def load(paths: list[Path]) -> tuple[list[ImageBlock], list[str]]:
    """Load the images, and say what was attached or why not, one line each."""
    images: list[ImageBlock] = []
    notes: list[str] = []
    for path in paths:
        try:
            image = load_image(path)
        except (OSError, ValueError) as error:
            notes.append(f"Not attached: {error}")
            continue
        images.append(image)
        notes.append(f"Attached {path.name} ({len(image.data) * 3 // 4 // 1000} KB)")
    return images, notes


def clipboard_image() -> ImageBlock:
    """The image on the clipboard. Raises ValueError saying why there is none."""
    data = _read_clipboard()
    mime_type = image_type(data)
    if mime_type is None:
        raise ValueError("The clipboard holds no PNG, JPEG, GIF or WebP image")
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError(f"The clipboard image is over {MAX_IMAGE_BYTES // 1_000_000} MB")
    return ImageBlock(mime_type=mime_type, data=base64.b64encode(data).decode())


def _read_clipboard() -> bytes:
    if sys.platform == "darwin":
        # AppleScript prints the PNG as «data PNGf89504E47...», in hexadecimal.
        done = _run(["osascript", "-e", "the clipboard as «class PNGf»"])
        return parse_applescript_data(done)
    for command in (
        ["wl-paste", "--no-newline", "--type", "image/png"],
        ["xclip", "-selection", "clipboard", "-target", "image/png", "-out"],
    ):
        if shutil.which(command[0]):
            return _run(command)
    raise ValueError("Reading the clipboard needs wl-paste or xclip. Drop the file instead")


def _run(command: list[str]) -> bytes:
    done = subprocess.run(command, capture_output=True, timeout=10)
    if done.returncode != 0 or not done.stdout:
        raise ValueError("The clipboard holds no image")
    return done.stdout


def parse_applescript_data(output: bytes) -> bytes:
    match = re.search(rb"\xc2\xabdata PNGf([0-9A-Fa-f]+)\xc2\xbb", output)
    if not match:
        raise ValueError("The clipboard holds no image")
    try:
        return binascii.unhexlify(match.group(1))
    except binascii.Error as error:
        raise ValueError("The clipboard image could not be read") from error
