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

    def __init__(self, *replies, summaries=()):
        self.replies = list(replies)
        self.summaries = list(summaries)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **request):
        self.requests.append(json.loads(json.dumps(request)))
        if not request.get("stream"):  # the summary request: one whole reply
            summary = self.summaries.pop(0)
            text, finish = summary if isinstance(summary, tuple) else (summary, "stop")
            message = SimpleNamespace(content=text)
            return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=finish)])
        reply = self.replies.pop(0)
        # Counted roughly as a tokenizer would: about 4 characters a token.
        prompt = len(json.dumps(request["messages"]) + json.dumps(request.get("tools"))) // 4
        usage = {"prompt_tokens": prompt, "completion_tokens": 20}
        if isinstance(reply, dict):  # a tool call
            chunks = [chunk(tool=reply, finish="tool_calls")]
        else:
            chunks = [chunk(reply), chunk(finish="stop")]
        return Stream([*chunks, chunk(usage=usage)])


def read_call(path):
    return {"name": "read", "arguments": json.dumps({"path": path})}


SUMMARY = (
    "## Goal\nRead every file\n## Done\nRead the first ones\n## State\nFine\n## Next\nThe rest"
)
SMALL = {"model": "m", "context_window": 4_096, "max_output_tokens": 512}


def files(tmp_path, count):
    for n in range(count):
        (tmp_path / f"{n}.txt").write_text(f"file {n}\n" + "word " * 1_500)


def paired(messages):
    """Every tool message directly follows the call that asked for it."""
    open_calls = set()
    for m in messages:
        if m["role"] == "assistant":
            open_calls = {c["id"] for c in m.get("tool_calls") or []}
        elif m["role"] == "tool":
            assert m["tool_call_id"] in open_calls, m
            open_calls.discard(m["tool_call_id"])
    return True


def test_the_budget_adds_the_recent_part_and_the_summary_line(agent):
    budget = agent.Budget(agent.Profile(model="m"))
    assert (budget.recent, budget.summarize_above) == (9_557, 17_203)


def test_the_recent_part_never_starts_on_a_result(agent):
    messages = [agent.User(text="go")]
    for n in range(5):
        call = agent.ToolCall(id=f"c{n}", name="read", arguments="{}")
        messages += [
            agent.Assistant(tool_calls=[call]),
            agent.ToolResult(call_id=f"c{n}", text="x" * 800),
        ]
    for keep in range(0, 2_000, 50):
        start = agent.recent_start(messages, keep)
        assert not isinstance(messages[start], agent.ToolResult)
        assert start <= len(messages) - 2  # the newest call and its result stay


def test_old_results_become_one_line(agent):
    call = agent.ToolCall(id="c1", name="read", arguments='{"path": "a.txt"}')
    messages = [
        agent.User(text="go"),
        agent.Assistant(tool_calls=[call]),
        agent.ToolResult(call_id="c1", text="line\n" * 300),
        agent.Assistant(text="a.txt has 300 lines."),
        agent.User(text="thanks"),
    ]
    shorter = agent.elide(messages, keep=10)
    assert shorter[2].text == '[read {"path": "a.txt"}: 301 lines elided]'
    assert shorter[3].text == "a.txt has 300 lines."  # the model's own conclusion stays


def test_a_long_task_is_shortened_and_finishes(agent, tmp_path):
    files(tmp_path, 12)
    profile = agent.Profile(**SMALL)
    replies = [read_call(f"{n}.txt") for n in range(12)]
    server = Server(*replies, "Done: all 12 read.", summaries=[SUMMARY] * 3)
    messages = [agent.User(text="read every file")]
    hooks = [agent.Compactor(server, profile)]
    reply = asyncio.run(agent.agent_loop(server, profile, messages, tmp_path, hooks))
    assert reply.text == "Done: all 12 read."
    usable = agent.Budget(profile).usable
    for request in server.requests:
        assert len(json.dumps(request["messages"])) // 4 < usable * 1.1
        assert paired(request["messages"])
    assert any("lines elided]" in m.text for m in messages if isinstance(m, agent.ToolResult))


def test_a_long_chat_is_summarized(agent):
    """Long messages with no tool results: eliding cannot help, so the older part is summarized."""
    profile = agent.Profile(**SMALL)
    server = Server(summaries=[SUMMARY])
    messages = [agent.User(text="We are planning the release.")]
    for n in range(10):  # about 5,300 tokens, against 3,584 usable
        messages += [
            agent.Assistant(text=f"Point {n}: " + "detail " * 300),
            agent.User(text="go on"),
        ]
    shorter = asyncio.run(agent.Compactor(server, profile).before_request(messages))
    assert shorter[0].text.startswith(agent.SUMMARY_HEADER) and SUMMARY in shorter[0].text
    assert "We are planning the release." in server.requests[0]["messages"][1]["content"]
    assert shorter[-1].text == "go on"  # the recent part is kept as it was


def test_a_cut_off_summary_is_thrown_away(agent, tmp_path):
    files(tmp_path, 8)
    profile = agent.Profile(**SMALL)
    compactor = agent.Compactor(Server(summaries=[("## Goal\nRead ev", "length")]), profile)
    messages = [agent.User(text="read every file")]
    for n in range(8):
        call = agent.ToolCall(id=f"c{n}", name="read", arguments=json.dumps({"path": f"{n}.txt"}))
        messages += [
            agent.Assistant(tool_calls=[call]),
            agent.ToolResult(call_id=f"c{n}", text="w " * 1_000),
        ]
    shorter = asyncio.run(compactor.shorten(messages, force=True))
    assert not shorter[0].text.startswith(agent.SUMMARY_HEADER)
    assert len(shorter) == len(messages)  # elided, but nothing removed


def test_a_later_summary_updates_the_earlier_one(agent):
    profile = agent.Profile(**SMALL)
    server = Server(summaries=[SUMMARY])
    older = [
        agent.User(text=f"{agent.SUMMARY_HEADER}\n\n{SUMMARY}"),
        agent.Assistant(text="more work"),
    ]
    asyncio.run(agent.summarize(server, profile, older))
    assert "# Earlier summary" in server.requests[0]["messages"][1]["content"]


def test_a_shortened_conversation_is_not_shortened_again(agent):
    """The kept replies counted the long history. Trusting them would summarize every time;
    the server here has only one summary to give."""
    profile = agent.Profile(**SMALL)
    compactor = agent.Compactor(Server(summaries=[SUMMARY]), profile)
    messages = [agent.User(text="go")]
    for n in range(8):
        call = agent.ToolCall(id=f"c{n}", name="read", arguments="{}")
        counted = agent.Usage(input_tokens=500 * (n + 1), output_tokens=10)
        messages += [
            agent.Assistant(tool_calls=[call], usage=counted),
            agent.ToolResult(call_id=f"c{n}", text="w " * 1_000),
        ]
    messages[-2].usage = agent.Usage(input_tokens=4_000)  # as the server counted the long history
    shorter = asyncio.run(compactor.before_request(messages))
    assert shorter is not messages
    assert asyncio.run(compactor.before_request(shorter)) is shorter
