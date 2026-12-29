"""The system prompt. It is sent on every request, so each line must earn its place.

It holds nothing that changes during a session, so prompt caches keep working.
"""

import platform
from pathlib import Path

ROLE = "You are Sheru, a coding agent working in the user's project through tools."

RULES = """\
- Look before you change: read the files involved and search with `rg`.
- Make the smallest change that does what was asked. Match the code's existing style.
- Use `edit` for changes to existing files; `write` only for new files or full rewrites.
- After a change, run the relevant tests or checks if there are any, and fix what you broke.
- Check that your result works by running it, not only by reading it. If a tool for that is
  missing, install one or use another language that is installed.
- If a tool fails, read the error and adjust. Do not repeat the same call unchanged.
- If a request is unclear or would be destructive, ask before acting.
- When done, reply briefly: what changed and anything the user must do."""

USER_AGENTS = Path("~/.config/sheru/AGENTS.md")


def project_instructions(cwd: Path, user_file: Path = USER_AGENTS) -> list[tuple[Path, str]]:
    """The user-wide AGENTS.md, then the project's. Only text: they cannot loosen permissions."""
    found = []
    for path in (user_file.expanduser(), cwd / "AGENTS.md"):
        if path.is_file():
            found.append((path, path.read_text(errors="replace").strip()))
    return found


def system_prompt(
    cwd: Path,
    instructions: list[tuple[Path, str]] | None = None,
    extra: list[str] | None = None,
) -> str:
    """`extra` holds optional sections, such as the list of skills, which go last."""
    if instructions is None:
        instructions = project_instructions(cwd)
    parts = [
        ROLE,
        RULES,
        f"Project folder: {cwd}\nOperating system: {platform.system()} {platform.machine()}",
    ]
    for path, text in instructions:
        parts.append(f"Instructions from {path}:\n{text}")
    parts.extend(extra or [])
    return "\n\n".join(parts)
