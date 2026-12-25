import pytest
from pydantic import ValidationError


def test_each_role_comes_back_as_its_own_class(agent):
    data = {"role": "tool", "call_id": "call_1", "text": "done"}
    assert isinstance(agent.MESSAGE.validate_python(data), agent.ToolResult)
    assert isinstance(agent.MESSAGE.validate_python({"role": "user", "text": "hi"}), agent.User)


def test_bad_data_is_stopped_where_it_enters(agent):
    with pytest.raises(ValidationError, match="call_id"):
        agent.MESSAGE.validate_python({"role": "tool", "text": "no id"})
    with pytest.raises(ValidationError):
        agent.MESSAGE.validate_python({"role": "robot", "text": "?"})


def test_default_lists_are_not_shared(agent):
    first, second = agent.Assistant(), agent.Assistant()
    first.tool_calls.append(agent.ToolCall(id="1", name="bash", arguments="{}"))
    assert second.tool_calls == []


def test_a_saved_conversation_loads_as_the_same_messages(agent, tmp_path):
    path = tmp_path / "saved.jsonl"
    messages = [
        agent.User(text="list files"),
        agent.Assistant(tool_calls=[agent.ToolCall(id="c1", name="bash", arguments='{"x": 1}')]),
        agent.ToolResult(call_id="c1", text="a.txt"),
        agent.Assistant(text="One file."),
    ]
    for message in messages:
        agent.save(path, message)
    assert agent.load(path) == messages


def test_the_loop_saves_and_sends_typed_messages(agent, fake, call, tmp_path):
    (tmp_path / "a.txt").write_text("hello")
    client = fake([call("read", path="a.txt")], "It says hello.")
    saved = tmp_path / "saved.jsonl"
    messages = [agent.User(text="read a.txt")]
    answer = agent.agent_loop(client, "m", messages, tmp_path, [], lambda m: agent.save(saved, m))
    assert answer == "It says hello."
    assert [type(m).__name__ for m in messages] == ["User", "Assistant", "ToolResult", "Assistant"]
    assert agent.load(saved) == messages[1:]
    sent = client.requests[1]["messages"]
    assert [m["role"] for m in sent] == ["system", "user", "assistant", "tool"]
    assert sent[2]["tool_calls"][0]["function"] == {
        "name": "read",
        "arguments": '{"path": "a.txt"}',
    }
    assert sent[3] == {"role": "tool", "tool_call_id": "call_1_0", "content": "hello"}


def test_a_continued_conversation_is_sent_whole(agent, fake, tmp_path):
    path = tmp_path / "saved.jsonl"
    agent.save(path, agent.User(text="my name is Ada"))
    agent.save(path, agent.Assistant(text="Hello Ada."))
    messages = agent.load(path) + [agent.User(text="what is my name?")]
    client = fake("Ada.")
    agent.agent_loop(client, "m", messages, tmp_path, [])
    assert [m["content"] for m in client.requests[0]["messages"][1:]] == [
        "my name is Ada",
        "Hello Ada.",
        "what is my name?",
    ]
