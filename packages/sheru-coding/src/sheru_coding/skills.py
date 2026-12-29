"""Skills, project notes, and trust for what a project folder can load.

A skill is a folder with a `SKILL.md` file: a name and description at the top, instructions
below (spec 04, "Skills"). Only one line per skill goes in the prompt; the model reads the file
with `read` when a task matches, so a skill costs almost nothing until it is used.

A cloned project can contain skills written by someone else, so a project's skills load only
after the user trusts the folder, and trust is asked again when its skill files change.
"""

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

USER_SKILLS = Path("~/.config/sheru/skills")
PROJECT_SKILLS = Path(".sheru/skills")
PROJECT_CONFIG = Path(".sheru/config.toml")
PROJECT_MCP = Path(".sheru/mcp.json")  # servers: commands that would run on your machine
PROJECT_PROMPTS = Path(".sheru/prompts")  # prompt templates: text someone else may have written
NOTES = Path(".sheru/notes.md")
TRUST_FILE = Path("~/.config/sheru/trusted.json")
LINE_LIMIT = 200  # characters per skill in the prompt
NOTES_LINES = 100


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    path: Path  # its SKILL.md


def parse(path: Path) -> Skill | None:
    """Read the `name:` and `description:` lines between the opening `---` lines."""
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        return None
    fields: dict[str, str] = {}
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            key, _, value = line.partition(":")
            fields[key.strip().lower()] = value.strip().strip("\"'")
    description = fields.get("description", "")
    if not description:
        return None  # without one the model cannot tell when to use it
    return Skill(fields.get("name") or path.parent.name, description, path)


def find_skills(folder: Path) -> list[Skill]:
    folder = folder.expanduser()
    if not folder.is_dir():
        return []
    found = (parse(path) for path in sorted(folder.glob("*/SKILL.md")))
    return [skill for skill in found if skill is not None]


def skills_section(skills: list[Skill]) -> str | None:
    if not skills:
        return None
    lines = ["Skills: when a task matches one, read its SKILL.md before you start."]
    for skill in skills:
        line = f"- {skill.name}: {' '.join(skill.description.split())} ({skill.path})"
        lines.append(line if len(line) <= LINE_LIMIT else line[: LINE_LIMIT - 1] + "…")
    return "\n".join(lines)


def notes_section(cwd: Path) -> str:
    """The project's notes, for facts worth keeping between sessions."""
    text = (
        f"Notes: keep facts worth remembering between sessions in {NOTES}: build and test "
        "commands, conventions, decisions. Edit it when you learn one."
    )
    path = cwd / NOTES
    if path.is_file():
        lines = path.read_text(errors="replace").splitlines()
        shown = "\n".join(lines[:NOTES_LINES])
        more = f"\n[{len(lines) - NOTES_LINES} more lines]" if len(lines) > NOTES_LINES else ""
        text += f"\nCurrent notes:\n{shown}{more}"
    return text


# --- Trust -----------------------------------------------------------------------------------


def user_skills() -> Path:
    return Path(os.environ.get("SHERU_USER_SKILLS", USER_SKILLS)).expanduser()


def _trust_file() -> Path:
    return Path(os.environ.get("SHERU_TRUST", TRUST_FILE)).expanduser()


def fingerprint(cwd: Path) -> str | None:
    """A hash of what trust covers, the project's skills, prompt templates and settings, or
    None if it has none of them."""
    files = sorted(
        p
        for folder in (PROJECT_SKILLS, PROJECT_PROMPTS)
        for p in (cwd / folder).rglob("*")
        if p.is_file()
    )
    for extra in (PROJECT_CONFIG, PROJECT_MCP):
        if (cwd / extra).is_file():
            files.append(cwd / extra)
    if not files:
        return None
    digest = hashlib.sha256()
    for path in files:
        digest.update(str(path.relative_to(cwd)).encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def _trusted() -> dict[str, str]:
    try:
        return json.loads(_trust_file().read_text())
    except (OSError, ValueError):
        return {}


def is_trusted(cwd: Path) -> bool:
    """True if the user trusted this folder's skills as they are now."""
    current = fingerprint(cwd)
    return current is not None and _trusted().get(str(cwd.resolve())) == current


def trust(cwd: Path) -> None:
    current = fingerprint(cwd)
    if current is None:
        return
    data = _trusted() | {str(cwd.resolve()): current}
    path = _trust_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2))
