import asyncio
import json
from types import SimpleNamespace

import pytest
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


def test_the_budget_for_a_32k_model(agent):
    budget = agent.Budget(agent.Profile(model="m"))
    assert (budget.reserve, budget.usable, budget.result_chars) == (4_096, 28_672, 14_336)


def test_the_estimate_starts_from_the_servers_count(agent):
    counted = agent.Assistant(text="ok", usage=agent.Usage(input_tokens=1_000, output_tokens=50))
    later = agent.User(text="x" * 400)
    assert agent.estimate([agent.User(text="hi"), counted, later]) == 1_050 + 104
    # Before any reply there is no count, so the system prompt and tools are estimated too.
    assert agent.estimate([agent.User(text="hi")]) == agent.fixed_tokens() + 4


def test_long_output_keeps_the_end_of_a_command_and_the_start_of_a_file(agent):
    hook = agent.ContextBudget(
        agent.Profile(model="m", context_window=4_096, max_output_tokens=512)
    )
    long = "start\n" + "x" * 20_000 + "\nERROR at the end"
    command = asyncio.run(hook.after_tool("bash", agent.Bash(command="make"), long))
    assert command.endswith("ERROR at the end") and command.startswith("[First")
    file = asyncio.run(hook.after_tool("read", agent.Read(path="a"), long))
    assert file.startswith("start") and "[Cut at" in file


def test_a_request_that_would_not_fit_is_not_sent(agent, tmp_path):
    for n in range(10):
        (tmp_path / f"{n}.txt").write_text("word " * 2_000)  # each is cut to about 450 tokens
    profile = agent.Profile(model="m", context_window=4_096, max_output_tokens=512)
    server = Server(*[read_call(f"{n}.txt") for n in range(10)], "never sent")
    messages = [agent.User(text="read every file")]
    hooks = [agent.ContextBudget(profile)]
    with pytest.raises(agent.ContextFull, match="only 3,584 of the 4,096 fit"):
        asyncio.run(agent.agent_loop(server, profile, messages, tmp_path, hooks))
    assert len(server.requests) < 10  # the request that would not fit was never sent
    assert isinstance(messages[-1], agent.ToolResult)  # and the conversation is still valid


def test_each_request_starts_with_the_one_before(agent, tmp_path):
    """Servers reuse their work for a prefix they have seen. Only appending keeps it."""
    (tmp_path / "a.txt").write_text("hello")
    profile = agent.Profile(model="m")
    server = Server(read_call("a.txt"), "It says hello.")
    messages = [agent.User(text="what is in a.txt?")]
    asyncio.run(
        agent.agent_loop(server, profile, messages, tmp_path, [agent.ContextBudget(profile)])
    )
    first, second = (r["messages"] for r in server.requests)
    assert second[: len(first)] == first


def test_context_report_names_the_parts(agent):
    profile = agent.Profile(model="m")
    report = agent.context_report([agent.User(text="hi")], profile)
    for part in ("System prompt", "Tool definitions", "Your messages", "Next request"):
        assert part in report
