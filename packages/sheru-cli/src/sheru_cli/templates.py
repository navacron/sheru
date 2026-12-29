"""Prompt templates: a Markdown file becomes a command. `review.md` is `/review`.

They come from `~/.config/sheru/prompts/`, and from the project's `.sheru/prompts/` only in a
trusted folder, since someone else may have written them. A project template replaces a user
template with the same name. A built-in command keeps its name. The arguments are split as a
shell would, and replace `$1` to `$9`, `$@` or `$ARGUMENTS`, and `${1:-default}` or
`${@:-default}` in the text. A template with none of those gets its arguments at the end.
"""

import os
import re
import shlex
from dataclasses import dataclass
from pathlib import Path

USER_PROMPTS = Path("~/.config/sheru/prompts")
PROJECT_PROMPTS = Path(".sheru/prompts")
NAME = re.compile(r"[a-z0-9][a-z0-9_-]*")
PLACEHOLDER = re.compile(r"\$\{(\d|@):-([^}]*)\}|\$(\d|@|ARGUMENTS)")


@dataclass(frozen=True)
class Template:
    name: str  # without the /
    description: str
    body: str
    path: Path


def user_prompts() -> Path:
    return Path(os.environ.get("SHERU_USER_PROMPTS", USER_PROMPTS)).expanduser()


def parse(path: Path) -> Template | None:
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return None
    fields: dict[str, str] = {}
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for end, line in enumerate(lines[1:], 1):
            if line.strip() == "---":
                text = "\n".join(lines[end + 1 :])
                break
            key, _, value = line.partition(":")
            fields[key.strip().lower()] = value.strip().strip("\"'")
    body = text.strip()
    if not body:
        return None
    first = body.splitlines()[0].strip("# ").strip()
    return Template(path.stem.lower(), fields.get("description") or first[:80], body, path)


def find(cwd: Path, trusted: bool, builtin: set[str]) -> tuple[dict[str, Template], list[str]]:
    """The templates by name, and a warning for each one skipped."""
    folders = [user_prompts()] + ([cwd / PROJECT_PROMPTS] if trusted else [])
    found: dict[str, Template] = {}
    warnings = []
    for folder in folders:
        for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
            template = parse(path)
            if template is None:
                continue
            if not NAME.fullmatch(template.name):
                warnings.append(f"Prompt {path.name} skipped: use letters, digits, - and _")
            elif "/" + template.name in builtin:
                warnings.append(f"Prompt {path.name} skipped: /{template.name} is a command")
            else:
                found[template.name] = template
    return found, warnings


def split(arguments: str) -> list[str]:
    """Shell-like words; text with an unmatched quote is split on spaces."""
    try:
        return shlex.split(arguments)
    except ValueError:
        return arguments.split()


def expand(template: Template, arguments: str) -> str:
    words = split(arguments)
    used = False

    def fill(match: re.Match[str]) -> str:
        nonlocal used
        used = True
        which = match.group(1) or match.group(3)
        default = match.group(2)
        if which in ("@", "ARGUMENTS"):
            value = " ".join(words)
        else:
            index = int(which) - 1
            value = words[index] if 0 <= index < len(words) else ""
        return value or (default or "")

    text = PLACEHOLDER.sub(fill, template.body)
    if not used and words:
        text += "\n\n" + arguments.strip()
    return text
