"""Sessions: every conversation saved as it happens, so it can be resumed or branched.

One SQLite file holds every session (spec 04, "Sessions"). Entries are only added, never
changed. A session's conversation is the path from its `head_id` back to the start, so moving
the head to an earlier entry starts a branch and keeps the old one.
"""

import os
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from pydantic import TypeAdapter
from sheru_agent import AgentEvent, HistoryReplaced, MessageAdded, TurnEnd
from sheru_ai import AssistantMessage, Message, ToolResultMessage, UserMessage

DEFAULT_PATH = Path("~/.local/share/sheru/sessions.db")
INTERRUPTED = "Interrupted: Sheru stopped before this call finished. Run it again if needed."
MESSAGE: TypeAdapter[Message] = TypeAdapter(Message)
MESSAGES: TypeAdapter[list[Message]] = TypeAdapter(list[Message])

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id          TEXT PRIMARY KEY,
    cwd         TEXT NOT NULL,
    title       TEXT,
    created_at  TEXT NOT NULL,
    head_id     TEXT,
    parent_session_id TEXT
);
CREATE TABLE IF NOT EXISTS entries (
    id          TEXT PRIMARY KEY,
    session_id  TEXT NOT NULL REFERENCES sessions(id),
    parent_id   TEXT REFERENCES entries(id),
    kind        TEXT NOT NULL,
    data        TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS entries_by_session ON entries(session_id);
"""


@dataclass(frozen=True)
class SessionInfo:
    id: str
    cwd: str
    title: str | None
    created_at: str
    head_id: str | None


@dataclass(frozen=True)
class Entry:
    id: str
    parent_id: str | None
    kind: str  # message | compaction | usage
    data: str  # JSON


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def default_path() -> Path:
    return Path(os.environ.get("SHERU_SESSIONS", DEFAULT_PATH)).expanduser()


class SessionStore:
    def __init__(self, path: Path | None = None) -> None:
        path = path or default_path()
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        new = not path.exists()
        self.db = sqlite3.connect(path)
        if new:
            path.chmod(0o600)  # sessions can hold secrets that tools printed
        self.db.executescript(SCHEMA)

    # --- Sessions ---

    def create(self, cwd: Path, parent_session_id: str | None = None) -> str:
        session_id = uuid.uuid4().hex[:12]
        with self.db:
            self.db.execute(
                "INSERT INTO sessions (id, cwd, created_at, parent_session_id) VALUES (?,?,?,?)",
                (session_id, str(cwd), _now(), parent_session_id),
            )
        return session_id

    def find(self, prefix: str) -> SessionInfo | None:
        """A session by its id, or by the start of it if that is unique."""
        rows = self.db.execute(
            "SELECT id, cwd, title, created_at, head_id FROM sessions WHERE id LIKE ?",
            (prefix + "%",),
        ).fetchall()
        return SessionInfo(*rows[0]) if len(rows) == 1 else None

    def latest(self, cwd: Path) -> SessionInfo | None:
        row = self.db.execute(
            "SELECT id, cwd, title, created_at, head_id FROM sessions "
            "WHERE cwd = ? AND head_id IS NOT NULL AND parent_session_id IS NULL "
            "ORDER BY created_at DESC, rowid DESC LIMIT 1",
            (str(cwd),),
        ).fetchone()
        return SessionInfo(*row) if row else None

    def recent(self, cwd: Path | None = None, limit: int = 20) -> list[SessionInfo]:
        query = (  # a subagent's session is listed under its parent's, not here
            "SELECT id, cwd, title, created_at, head_id FROM sessions "
            "WHERE head_id IS NOT NULL AND parent_session_id IS NULL"
        )
        params: tuple = ()
        if cwd is not None:
            query += " AND cwd = ?"
            params = (str(cwd),)
        query += " ORDER BY created_at DESC, rowid DESC LIMIT ?"
        return [SessionInfo(*row) for row in self.db.execute(query, (*params, limit))]

    def children(self, session_id: str) -> list[SessionInfo]:
        """Sessions started from this one: its subagents' (spec 05), oldest first."""
        rows = self.db.execute(
            "SELECT id, cwd, title, created_at, head_id FROM sessions "
            "WHERE parent_session_id = ? ORDER BY created_at, rowid",
            (session_id,),
        )
        return [SessionInfo(*row) for row in rows]

    def delete(self, session_id: str) -> None:
        """Delete a session and its subagents' sessions."""
        for child in self.children(session_id):
            self.delete(child.id)
        with self.db:
            self.db.execute("DELETE FROM entries WHERE session_id = ?", (session_id,))
            self.db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))

    # --- Entries ---

    def head(self, session_id: str) -> str | None:
        row = self.db.execute("SELECT head_id FROM sessions WHERE id = ?", (session_id,)).fetchone()
        return row[0] if row else None

    def append(self, session_id: str, kind: str, data: str) -> str:
        """Add an entry after the head, and make it the head."""
        entry_id = uuid.uuid4().hex[:12]
        with self.db:
            self.db.execute(
                "INSERT INTO entries (id, session_id, parent_id, kind, data, created_at) "
                "VALUES (?,?,?,?,?,?)",
                (entry_id, session_id, self.head(session_id), kind, data, _now()),
            )
            self.db.execute("UPDATE sessions SET head_id = ? WHERE id = ?", (entry_id, session_id))
        return entry_id

    def set_title(self, session_id: str, title: str) -> None:
        with self.db:
            self.db.execute(
                "UPDATE sessions SET title = ? WHERE id = ? AND title IS NULL", (title, session_id)
            )

    def rename(self, session_id: str, title: str) -> None:
        """Set the title, even if it has one: /name. Later messages leave it as it is."""
        with self.db:
            self.db.execute("UPDATE sessions SET title = ? WHERE id = ?", (title, session_id))

    def copy(self, session_id: str, cwd: Path, before: str | None = None, title: str = "") -> str:
        """A new session holding this one's conversation, from the start to the head, or to
        just before entry `before`: /clone and /fork. The original is not changed."""
        new = self.create(cwd)
        for entry in self.path(session_id):
            if entry.id == before:
                break
            self.append(new, entry.kind, entry.data)
        if title:
            self.rename(new, title)
        return new

    def branch(self, session_id: str, entry_id: str | None) -> None:
        """Continue from `entry_id`, an earlier entry: the later ones stay, on the old branch."""
        with self.db:
            self.db.execute("UPDATE sessions SET head_id = ? WHERE id = ?", (entry_id, session_id))

    def path(self, session_id: str) -> list[Entry]:
        """The entries from the start of the conversation to its head."""
        rows = self.db.execute(
            "SELECT id, parent_id, kind, data FROM entries WHERE session_id = ?", (session_id,)
        ).fetchall()
        by_id = {row[0]: Entry(*row) for row in rows}
        entries: list[Entry] = []
        current = self.head(session_id)
        while current is not None:
            entry = by_id[current]
            entries.append(entry)
            current = entry.parent_id
        return entries[::-1]

    def messages(self, session_id: str) -> list[Message]:
        """The conversation at the head: messages, with compactions applied in place."""
        return answered(messages_on(self.path(session_id)))


def messages_on(entries: list[Entry]) -> list[Message]:
    messages: list[Message] = []
    for entry in entries:
        if entry.kind == "message":
            messages.append(MESSAGE.validate_json(entry.data))
        elif entry.kind == "compaction":
            messages = MESSAGES.validate_json(entry.data)
    return messages


def answered(messages: list[Message]) -> list[Message]:
    """Give every tool call a result. A crash can leave calls with none, and providers reject
    such a conversation. Results follow their calls directly, so a missing one goes right after
    the results that do exist."""
    result: list[Message] = []
    index = 0
    while index < len(messages):
        message = messages[index]
        result.append(message)
        index += 1
        if not isinstance(message, AssistantMessage) or not message.tool_calls:
            continue
        found: list[ToolResultMessage] = []
        while index < len(messages) and isinstance(messages[index], ToolResultMessage):
            found.append(messages[index])  # type: ignore[arg-type]
            index += 1
        result.extend(found)
        answered_ids = {r.call_id for r in found}
        for call in message.tool_calls:
            if call.id not in answered_ids:
                result.append(
                    ToolResultMessage(
                        call_id=call.id, tool_name=call.name, text=INTERRUPTED, is_error=True
                    )
                )
    return result


class Recorder:
    """Saves a running agent's events to a session as they happen."""

    def __init__(self, store: SessionStore, session_id: str) -> None:
        self.store = store
        self.session_id = session_id

    def load(self) -> list[Message]:
        return self.store.messages(self.session_id)

    async def record(self, event: AgentEvent) -> None:
        match event:
            case MessageAdded(message=message):
                self.store.append(self.session_id, "message", message.model_dump_json())
                if isinstance(message, UserMessage) and not message.text.startswith("["):
                    self.store.set_title(self.session_id, " ".join(message.text.split())[:60])
            case HistoryReplaced(messages=messages):
                self.store.append(
                    self.session_id, "compaction", MESSAGES.dump_json(messages).decode()
                )
            case TurnEnd(usage=usage):
                self.store.append(self.session_id, "usage", usage.model_dump_json())
