import asyncio
import json
from types import SimpleNamespace

from openai.types.chat import ChatCompletionChunk


def chunk(content=None, finish=None, usage=None, tool=None):
    delta = {"content": content} if content else {}
    if tool:
        delta["tool_calls"] = [{"index": 0, "id": "c1", "type": "function", "function": tool}]
    data = {"id": "x", "object": "chat.completion.chunk", "created": 0, "model": "m"}
    data["choices"] = [] if usage else [{"index": 0, "delta": delta, "finish_reason": finish}]
    if usage:
        data["usage"] = usage | {"total_tokens": 0}
    return ChatCompletionChunk.model_validate(data)


class Stream:
    def __init__(self, chunks):
        self.chunks = iter(chunks)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *error):
        pass

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self.chunks)
        except StopIteration:
            raise StopAsyncIteration from None


class Server:
    """Plays back replies, and reports usage as a real server does: last, in its own chunk."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **request):
        self.requests.append(json.loads(json.dumps(request)))
        reply = self.replies.pop(0)
        # Counted roughly as a tokenizer would: about 4 characters a token.
        prompt = len(json.dumps(request["messages"]) + json.dumps(request["tools"])) // 4
        usage = {"prompt_tokens": prompt, "completion_tokens": 20}
        if isinstance(reply, dict):  # a tool call
            chunks = [chunk(tool=reply, finish="tool_calls")]
        else:
            chunks = [chunk(reply), chunk(finish="stop")]
        return Stream([*chunks, chunk(usage=usage)])


def read_call(path):
    return {"name": "read", "arguments": json.dumps({"path": path})}


def texts(messages):
    return [m.text for m in messages]


def test_a_conversation_is_saved_as_it_happens_and_resumes(agent, tmp_path):
    (tmp_path / "a.txt").write_text("hello")
    session = agent.Session(tmp_path / "s.jsonl")
    profile = agent.Profile(model="m")
    messages = [agent.User(text="what is in a.txt?")]
    session.add(messages[0])
    server = Server(read_call("a.txt"), "It says hello.")
    asyncio.run(agent.agent_loop(server, profile, messages, tmp_path, [], session.add))
    again = agent.Session(tmp_path / "s.jsonl").messages()
    assert again == messages and again[-1].text == "It says hello."


def test_a_compaction_is_one_more_entry_and_keeps_the_originals(agent, tmp_path):
    session = agent.Session(tmp_path / "s.jsonl")
    for text in ("one", "two"):
        session.add(agent.User(text=text))
    session.replace([agent.User(text="[Summary] one and two")])
    session.add(agent.User(text="three"))
    reloaded = agent.Session(tmp_path / "s.jsonl")
    assert texts(reloaded.messages()) == ["[Summary] one and two", "three"]
    assert len((tmp_path / "s.jsonl").read_text().splitlines()) == 4  # nothing was rewritten


def test_going_back_starts_a_branch_and_keeps_the_old_one(agent, tmp_path):
    path = tmp_path / "s.jsonl"
    session = agent.Session(path)
    for text in ("first", "second", "third"):
        session.add(agent.User(text=text))
    session.go_back(session.prompts()[1])
    session.add(agent.User(text="instead"))
    assert texts(session.messages()) == ["first", "instead"]
    reloaded = agent.Session(path)
    assert texts(reloaded.messages()) == ["first", "instead"]  # the move was saved too
    assert len(reloaded.entries) == 4  # "second" and "third" are still there


def test_after_a_crash_every_call_gets_a_result(agent, tmp_path):
    path = tmp_path / "s.jsonl"
    session = agent.Session(path)
    calls = [agent.ToolCall(id=c, name="bash", arguments='{"command": "ls"}') for c in ("a", "b")]
    session.add(agent.User(text="go"))
    session.add(agent.Assistant(tool_calls=calls, stop="tool_calls"))
    session.add(agent.ToolResult(call_id="a", text="ok"))
    # Killed here, before b's result: nothing else was written.
    messages = agent.Session(path).messages()
    assert [type(m).__name__ for m in messages] == ["User", "Assistant", "ToolResult", "ToolResult"]
    assert messages[3].call_id == "b" and messages[3].text == agent.INTERRUPTED


def test_the_file_only_grows(agent, tmp_path):
    path = tmp_path / "s.jsonl"
    session = agent.Session(path)
    before = ""
    for step in range(4):
        session.add(agent.User(text=f"message {step}"))
        if step == 2:
            session.go_back(session.prompts()[0])
        now = path.read_text()
        assert now.startswith(before)
        before = now


def test_a_half_written_last_line_is_dropped(agent, tmp_path):
    path = tmp_path / "s.jsonl"
    session = agent.Session(path)
    session.add(agent.User(text="kept"))
    with path.open("a") as file:
        file.write('{"id": "x", "parent": null, "kind": "mess')  # killed mid-write
    assert texts(agent.Session(path).messages()) == ["kept"]
