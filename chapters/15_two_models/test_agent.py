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


class Worker:
    """The working model: plays back replies, streamed, as chapter 14's tests do."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **request):
        self.requests.append(json.loads(json.dumps(request)))
        reply = self.replies.pop(0)
        usage = {"prompt_tokens": 100, "completion_tokens": 20}
        if isinstance(reply, dict):  # a tool call
            chunks = [chunk(tool=reply, finish="tool_calls")]
        else:
            chunks = [chunk(reply), chunk(finish="stop")]
        return Stream([*chunks, chunk(usage=usage)])


class AdvisorServer:
    """The advisor: answers without streaming, or raises if told to."""

    def __init__(self, *replies, finish="stop"):
        self.replies = list(replies)
        self.finish = finish
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **request):
        self.requests.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        message = SimpleNamespace(content=reply)
        usage = SimpleNamespace(prompt_tokens=500, completion_tokens=40)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=message, finish_reason=self.finish)], usage=usage
        )


def advice_call(question="What next?"):
    return {"name": "advisor", "arguments": json.dumps({"question": question})}


def run(agent, worker, messages, tmp_path, system):
    profile = agent.Profile(model="small")
    asyncio.run(agent.agent_loop(worker, profile, messages, tmp_path, [], system=system))


def with_advisor(agent, server, messages, **options):
    advisor = agent.Advisor(server, agent.Profile(model="big"), messages, **options)
    agent.add_advisor(advisor)
    return advisor


def test_no_advisor_means_no_tool_and_no_prompt_lines(agent):
    assert "advisor" not in agent.REGISTRY
    assert "Advisor:" not in agent.system_prompt([])


def test_the_advisor_sees_the_conversation_and_has_no_tools(agent, tmp_path):
    messages = [agent.User(text="Fix the bug in parse.py")]
    server = AdvisorServer("Read the tests first.")
    advisor = with_advisor(agent, server, messages)
    system = agent.system_prompt([], advisor=advisor)
    worker = Worker(advice_call("Where do I start?"), "Done.")
    run(agent, worker, messages, tmp_path, system)

    request = server.requests[0]
    assert "tools" not in request and request["model"] == "big"
    asked = request["messages"][1]["content"]
    assert "Fix the bug in parse.py" in asked and "Where do I start?" in asked
    assert messages[2].text == "Read the tests first."  # the advice is the tool's result
    assert "advisor" in [t["function"]["name"] for t in worker.requests[0]["tools"]]
    assert "Advisor:" in worker.requests[0]["messages"][0]["content"]
    assert advisor.usage.input_tokens == 500  # counted apart from the working model


def test_at_most_max_calls_per_user_message(agent, tmp_path):
    messages = [agent.User(text="task")]
    server = AdvisorServer("one", "two")
    advisor = with_advisor(agent, server, messages, max_calls=2)
    run(agent, Worker(advice_call(), advice_call(), advice_call(), "ok"), messages, tmp_path, "")
    assert len(server.requests) == 2
    assert "asked 2 times" in messages[6].text
    advisor.new_message()  # the next user message may ask again
    assert advisor.calls == 0


def test_asked_once_and_a_no_sends_nothing(agent, tmp_path):
    asked = []
    messages = [agent.User(text="task")]
    server = AdvisorServer()
    with_advisor(agent, server, messages, confirm=lambda: asked.append(1) or False)
    run(agent, Worker(advice_call(), advice_call(), "ok"), messages, tmp_path, "")
    assert asked == [1] and server.requests == []
    assert "did not allow" in messages[2].text


def test_a_failure_is_a_tool_error_not_a_crash(agent, tmp_path):
    messages = [agent.User(text="task")]
    with_advisor(agent, AdvisorServer(ConnectionError("refused")), messages)
    run(agent, Worker(advice_call(), "Carried on alone."), messages, tmp_path, "")
    assert messages[2].text.startswith("Error: the advisor failed: ConnectionError")
    assert messages[-1].text == "Carried on alone."


def test_cut_off_advice_says_so(agent, tmp_path):
    messages = [agent.User(text="task")]
    with_advisor(agent, AdvisorServer("Step one is", finish="length"), messages)
    run(agent, Worker(advice_call(), "ok"), messages, tmp_path, "")
    assert messages[2].text.endswith("[cut off at the length limit]")


def test_a_long_conversation_keeps_its_start_and_end(agent):
    text = "TASK " + "x" * 100_000 + " LATEST"
    kept = agent.fit(text, 20_000)
    assert len(kept) <= 20_000
    assert kept.startswith("TASK") and kept.endswith("LATEST") and "left out" in kept
