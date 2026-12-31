"""Each test replays a stream the way some real server sends it."""

from types import SimpleNamespace

import pytest
from openai.types.chat import ChatCompletionChunk


def chunk(delta=None, finish=None, usage=None, choices=True):
    data = {"id": "x", "object": "chat.completion.chunk", "created": 0, "model": "m"}
    data["choices"] = (
        [{"index": 0, "delta": delta or {}, "finish_reason": finish}] if choices else []
    )
    if usage:
        data["usage"] = usage
    return ChatCompletionChunk.model_validate(data)


def part(index, id=None, name=None, arguments=""):
    function = {"arguments": arguments} | ({"name": name} if name else {})
    return {"tool_calls": [{"index": index, "id": id, "type": "function", "function": function}]}


def collect(agent, chunks):
    shown = []
    reply = agent.Reply(lambda kind, text: shown.append((kind, text)))
    for c in chunks:
        reply.add(c)
    return reply.finish(), shown


def test_text_is_shown_as_it_arrives_and_joined(agent):
    message, shown = collect(agent, [chunk({"content": "Hel"}), chunk({"content": "lo"}, "stop")])
    assert message.text == "Hello" and message.stop == "stop"
    assert shown == [("text", "Hel"), ("text", "lo")]


def test_parallel_calls_are_kept_apart_by_index(agent):
    message, _ = collect(
        agent,
        [
            chunk(part(0, "a", "read", '{"pa')),
            chunk(part(1, "b", "read", '{"path": "y"}')),
            chunk(part(0, arguments='th": "x"}')),
            chunk(finish="tool_calls"),
        ],
    )
    assert [(c.id, c.arguments) for c in message.tool_calls] == [
        ("a", '{"path": "x"}'),
        ("b", '{"path": "y"}'),
    ]


def test_a_server_that_numbers_every_call_zero(agent):
    message, _ = collect(
        agent,
        [
            chunk(part(0, "a", "read", '{"path": "x"}')),
            chunk(part(0, "b", "read", '{"path": "y"}')),
            chunk(finish="tool_calls"),
        ],
    )
    assert [c.id for c in message.tool_calls] == ["a", "b"]


def test_a_missing_id_is_made_up(agent):
    message, _ = collect(agent, [chunk(part(0, None, "bash", "{}")), chunk(finish="tool_calls")])
    assert message.tool_calls[0].id.startswith("call_")


def test_calls_count_even_when_the_server_says_stop(agent):
    message, _ = collect(agent, [chunk(part(0, "a", "bash", "{}")), chunk(finish="stop")])
    assert message.stop == "tool_calls"


def test_a_stream_that_just_ends_is_an_error(agent):
    with pytest.raises(ConnectionError):
        collect(agent, [chunk({"content": "Half a rep"})])


def test_thinking_is_collected_shown_and_sent_back(agent):
    message, shown = collect(
        agent,
        [
            chunk({"reasoning_content": "The user wants "}),
            chunk({"reasoning": "a greeting."}),  # the other name servers use
            chunk({"content": "Hi!"}, "stop"),
        ],
    )
    assert message.thinking == "The user wants a greeting."
    assert shown[0] == ("thinking", "The user wants ")
    assert agent.to_openai([message])[1] == {
        "role": "assistant",
        "content": "Hi!",
        "reasoning_content": "The user wants a greeting.",
    }


def test_usage_arrives_last_with_no_choices(agent):
    usage = {
        "prompt_tokens": 1200,
        "completion_tokens": 30,
        "total_tokens": 1230,
        "prompt_tokens_details": {"cached_tokens": 1000},
    }
    message, _ = collect(
        agent, [chunk({"content": "ok"}, "stop"), chunk(usage=usage, choices=False)]
    )
    assert message.usage == agent.Usage(input_tokens=1200, cached_tokens=1000, output_tokens=30)


class Scripted:
    """A client that replays one list of chunks per request."""

    def __init__(self, *streams):
        self.streams = list(streams)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **request):
        self.requests.append(request)
        return iter(self.streams.pop(0))


def test_a_cut_off_call_is_not_run(agent, tmp_path):
    client = Scripted(
        [
            chunk(part(0, "a", "write", '{"path": "big.txt", "content": "lots of')),
            chunk(finish="length"),
        ],
        [chunk({"content": "I will write it in parts."}, "stop")],
    )
    messages = [agent.User(text="write a big file")]
    agent.agent_loop(client, "m", messages, tmp_path, [])
    assert messages[2].text == agent.CUT_OFF
    assert not (tmp_path / "big.txt").exists()


def test_invalid_json_goes_back_to_the_model(agent, tmp_path):
    client = Scripted(
        [chunk(part(0, "a", "read", '{"path": ')), chunk(finish="tool_calls")],
        [chunk({"content": "Sorry."}, "stop")],
    )
    messages = [agent.User(text="read it")]
    reply = agent.agent_loop(client, "m", messages, tmp_path, [])
    assert messages[2].text.startswith("Error: invalid arguments")
    assert reply.text == "Sorry."


def test_the_loop_streams_and_asks_for_usage(agent, fake, call, tmp_path):
    (tmp_path / "a.txt").write_text("hello")
    client = fake([call("read", path="a.txt")], "It says hello.")
    shown = []
    reply = agent.agent_loop(
        client, "m", [agent.User(text="read")], tmp_path, [], show=lambda k, t: shown.append(t)
    )
    assert reply.text == "It says hello." and "".join(shown) == "It says hello."
    assert client.requests[0]["stream"] is True
    assert client.requests[0]["stream_options"] == {"include_usage": True}
