import asyncio
from types import SimpleNamespace

import pytest
from openai.types.chat import ChatCompletionChunk
from pydantic import ValidationError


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
    """Answers every request with `answer(request)`, a list of chunks."""

    def __init__(self, answer):
        self.answer = answer
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **request):
        self.requests.append(request)
        return Stream(self.answer(request))


def test_settings_come_from_the_file_and_are_checked(agent, tmp_path):
    path = tmp_path / "model.toml"
    assert agent.load_profile(path, "qwen").context_window == 32_768
    path.write_text("context_window = 65536\n[extra_body]\nnum_ctx = 65536\n")
    profile = agent.load_profile(path, "qwen")
    assert (profile.context_window, profile.extra_body) == (65536, {"num_ctx": 65536})
    path.write_text("context_windw = 65536\n")
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        agent.load_profile(path, "qwen")
    path.write_text("context_window = 100\n")
    with pytest.raises(ValidationError, match="greater than or equal to 1024"):
        agent.load_profile(path, "qwen")


async def test_every_request_uses_the_profile(agent, tmp_path):
    server = Server(lambda request: [chunk("hi", "stop")])
    profile = agent.Profile(model="qwen", max_output_tokens=512, extra_body={"top_k": 20})
    await agent.agent_loop(server, profile, [agent.User(text="hi")], tmp_path, [])
    request = server.requests[0]
    assert (request["model"], request["max_tokens"], request["extra_body"]) == (
        "qwen",
        512,
        {"top_k": 20},
    )


async def test_tool_calls_must_be_right_five_times(agent):
    answers = iter(['{"a": 17, "b": 25}'] * 4 + ['{"a": "17", "b": 25}'])

    def answer(request):
        return [chunk(tool={"name": "add", "arguments": next(answers)}), chunk(finish="tool_calls")]

    ok, detail = await agent.check_tool_calls(Server(answer), agent.Profile(model="m"))
    assert not ok and detail.startswith("4 of 5 correct")


async def test_a_server_that_keeps_the_whole_prompt_passes(agent):
    def answer(request):
        usage = {"prompt_tokens": 24_700, "completion_tokens": 5}
        return [chunk("PELICAN-42", "stop"), chunk(usage=usage)]

    ok, _ = await agent.check_context(Server(answer), agent.Profile(model="m"))
    assert ok


async def test_a_server_that_drops_the_start_fails(agent):
    def answer(request):  # like a server left at a 4,096-token default
        return [
            chunk("I don't know.", "stop"),
            chunk(usage={"prompt_tokens": 4096, "completion_tokens": 4}),
        ]

    ok, detail = await agent.check_context(Server(answer), agent.Profile(model="m"))
    assert not ok and "reports 4,096" in detail


async def test_a_nearly_full_context_is_reported(agent, tmp_path, capsys):
    usage = {"prompt_tokens": 30_000, "completion_tokens": 5}
    server = Server(lambda request: [chunk("ok", "stop"), chunk(usage=usage)])
    await agent.agent_loop(server, agent.Profile(model="m"), [agent.User(text="hi")], tmp_path, [])
    assert "30,000 of 32,768" in capsys.readouterr().out


def test_run_does_one_task_and_reports_its_tokens(agent, afake, call, tmp_path):
    client = afake([call("write", path="done.txt", content="yes")], "Done.")
    profile = agent.Profile(model="m")
    asyncio.run(agent.run_once(client, profile, tmp_path, "write done.txt"))
    assert (tmp_path / "done.txt").read_text() == "yes"
    assert agent.Usage.model_validate_json((tmp_path / ".usage.json").read_text())
