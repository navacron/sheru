"""Sessions: saved as they happen, resumed, branched, and repaired after a crash."""

from pathlib import Path

from sheru_agent import HistoryReplaced, MessageAdded
from sheru_ai import (
    AssistantMessage,
    FakeProvider,
    ModelProfile,
    ToolCall,
    ToolResultMessage,
    UserMessage,
    reply,
)
from sheru_coding import CodingAgent
from sheru_coding.sessions import INTERRUPTED, Recorder, SessionStore

MODEL = ModelProfile(id="m", context_window=32_768, max_output_tokens=1_000)


def agent_for(provider: FakeProvider, cwd: Path, recorder: Recorder) -> CodingAgent:
    agent = CodingAgent(provider, MODEL, cwd, None, recorder.record, system="Be brief.")
    agent.messages = recorder.load()
    return agent


async def test_a_conversation_is_saved_as_it_happens_and_resumes(tmp_path):
    store = SessionStore(tmp_path / "s.db")
    recorder = Recorder(store, store.create(tmp_path))
    first = agent_for(FakeProvider(reply("Hello.")), tmp_path, recorder)
    await first.prompt("hi")
    assert store.messages(recorder.session_id) == first.messages

    provider = FakeProvider(reply("You said hi."))
    again = agent_for(provider, tmp_path, Recorder(store, recorder.session_id))
    await again.prompt("what did I say?")
    sent = provider.requests[0].messages
    assert [m.text for m in sent if isinstance(m, UserMessage)] == ["hi", "what did I say?"]
    assert store.find(recorder.session_id[:6]).title == "hi"  # type: ignore[union-attr]


async def test_a_compaction_replaces_the_history_and_later_messages_follow(tmp_path):
    store = SessionStore(tmp_path / "s.db")
    recorder = Recorder(store, store.create(tmp_path))
    for text in ("one", "two"):
        await recorder.record(MessageAdded(message=UserMessage(text=text)))
    summary = UserMessage(text="[Summary] one and two")
    await recorder.record(HistoryReplaced(messages=[summary]))
    await recorder.record(MessageAdded(message=UserMessage(text="three")))
    assert [m.text for m in store.messages(recorder.session_id)] == [summary.text, "three"]  # type: ignore[union-attr]
    assert len(store.path(recorder.session_id)) == 4  # the originals are still stored


async def test_branching_continues_from_an_earlier_message_and_keeps_the_old_one(tmp_path):
    store = SessionStore(tmp_path / "s.db")
    recorder = Recorder(store, store.create(tmp_path))
    for text in ("first", "second", "third"):
        await recorder.record(MessageAdded(message=UserMessage(text=text)))
    second = store.path(recorder.session_id)[1]
    store.branch(recorder.session_id, second.parent_id)
    await recorder.record(MessageAdded(message=UserMessage(text="instead")))
    assert [m.text for m in store.messages(recorder.session_id)] == ["first", "instead"]  # type: ignore[union-attr]
    rows = store.db.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
    assert rows == 4


async def test_calls_left_without_results_by_a_crash_get_one(tmp_path):
    store = SessionStore(tmp_path / "s.db")
    recorder = Recorder(store, store.create(tmp_path))
    calls = [ToolCall(id=c, name="bash", arguments={"command": "ls"}) for c in ("a", "b")]
    asked = AssistantMessage(content=calls, stop_reason="tool_calls", model="m")
    done = ToolResultMessage(call_id="a", tool_name="bash", text="ok")
    for message in (UserMessage(text="go"), asked, done):
        await recorder.record(MessageAdded(message=message))
    # Sheru was killed here, before b's result. Then the user typed again.
    await recorder.record(MessageAdded(message=UserMessage(text="still there?")))
    messages = store.messages(recorder.session_id)
    assert [type(m).__name__ for m in messages] == [
        "UserMessage",
        "AssistantMessage",
        "ToolResultMessage",
        "ToolResultMessage",
        "UserMessage",
    ]
    assert messages[3].text == INTERRUPTED and messages[3].call_id == "b"  # type: ignore[union-attr]


def test_finding_listing_and_deleting(tmp_path):
    store = SessionStore(tmp_path / "s.db")
    old, new = store.create(tmp_path), store.create(tmp_path)
    store.create(tmp_path / "elsewhere")
    for session_id in (old, new):
        store.append(session_id, "message", UserMessage(text="x").model_dump_json())
    assert store.latest(tmp_path).id == new  # type: ignore[union-attr]
    assert [s.id for s in store.recent(tmp_path)] == [new, old]
    store.delete(new)
    assert store.find(new) is None and store.latest(tmp_path).id == old  # type: ignore[union-attr]


def test_the_file_is_private(tmp_path):
    SessionStore(tmp_path / "s.db")
    assert (tmp_path / "s.db").stat().st_mode & 0o777 == 0o600


def test_a_subagents_session_hangs_under_its_parent(tmp_path):
    store = SessionStore(tmp_path / "s.db")
    parent = store.create(tmp_path)
    store.append(parent, "message", UserMessage(text="parent").model_dump_json())
    child = store.create(tmp_path, parent_session_id=parent)
    store.append(child, "message", UserMessage(text="child").model_dump_json())
    assert store.latest(tmp_path).id == parent  # sheru -c never continues a child
    assert [s.id for s in store.recent(tmp_path)] == [parent]
    assert [s.id for s in store.children(parent)] == [child]
    store.delete(parent)
    assert store.find(child) is None
