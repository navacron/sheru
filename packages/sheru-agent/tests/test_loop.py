"""One section per rule in docs/specs/03-agent.md."""

import asyncio
from collections import Counter
from pathlib import Path

import pytest
from pydantic import BaseModel
from sheru_agent import (
    AgentConfig,
    AgentEnd,
    FunctionTool,
    Hooks,
    MessageAdded,
    ToolEnd,
    ToolOutput,
    ToolRegistry,
    ToolUpdate,
    run_agent,
)
from sheru_ai import (
    AssistantMessage,
    ContextOverflowError,
    FakeProvider,
    ModelProfile,
    ThinkingBlock,
    ToolCall,
    ToolResultMessage,
    TransientError,
    UserMessage,
    reply,
)

MODEL = ModelProfile(id="fake", context_window=1000, max_output_tokens=100)


class Args(BaseModel):
    name: str
    delay: float = 0


class Bench:
    """Runs the loop with two tools: `look` (parallel) and `change` (sequential)."""

    def __init__(self, *script, hooks=(), max_turns=20) -> None:
        self.log: list[str] = []
        self.events = []
        self.messages = []
        self.provider = FakeProvider(*script)
        self.config = AgentConfig(
            provider=self.provider,
            model=MODEL,
            system="sys",
            tools=ToolRegistry(
                [
                    FunctionTool("look", "Look", Args, self._work, sequential=False),
                    FunctionTool("change", "Change", Args, self._work),
                ]
            ),
            cwd=Path("."),
            hooks=list(hooks),
            max_turns=max_turns,
        )

    async def _work(self, args: Args, ctx) -> ToolOutput:
        self.log.append(f"start {args.name}")
        if args.name == "crash":
            raise RuntimeError("boom")
        await ctx.on_update("working")
        await asyncio.sleep(args.delay)
        self.log.append(f"end {args.name}")
        return ToolOutput(text=f"did {args.name}")

    async def _emit(self, event) -> None:
        self.events.append(event)

    async def run(self, prompt="go") -> AgentEnd:
        try:
            end = await run_agent(self.config, self.messages, prompt, self._emit)
        finally:
            self.check()
        assert self.events[-1] == end
        return end

    def check(self) -> None:
        """Rule 1: every call is followed by exactly one result, in order."""
        waiting: list[str] = []
        for message in self.messages:
            if isinstance(message, ToolResultMessage):
                assert waiting and waiting.pop(0) == message.call_id
                continue
            assert not waiting, f"unanswered calls: {waiting}"
            if isinstance(message, AssistantMessage):
                waiting = [c.id for c in message.tool_calls]
        assert not waiting, f"unanswered calls: {waiting}"

    @property
    def results(self) -> list[ToolResultMessage]:
        return [m for m in self.messages if isinstance(m, ToolResultMessage)]


ids = iter(range(10_000))


def call(tool: str, name: str = "x", **args) -> ToolCall:
    return ToolCall(id=f"c{next(ids)}", name=tool, arguments={"name": name, **args})


async def test_answer_without_tools():
    bench = Bench(reply("hello"))
    end = await bench.run()
    assert end.reason == "done"
    assert [m.role for m in bench.messages] == ["user", "assistant"]


async def test_tool_result_goes_back_to_the_model():
    bench = Bench(reply(call("look")), reply("done"))
    await bench.run()
    assert bench.provider.requests[1].messages[-1].text == "did x"
    assert any(isinstance(e, ToolUpdate) and e.text == "working" for e in bench.events)
    assert [m for e in bench.events if isinstance(e, MessageAdded) for m in [e.message]] == (
        bench.messages
    )


async def test_conversation_continues():
    bench = Bench(reply("one"), reply("two"))
    await bench.run("first")
    await bench.run("second")
    assert [m.role for m in bench.messages] == ["user", "assistant"] * 2


# Rule 2: order of execution


async def test_parallel_calls_overlap_but_results_stay_in_order():
    bench = Bench(reply(call("look", "slow", delay=0.05), call("look", "fast")), reply("ok"))
    await bench.run()
    assert bench.log == ["start slow", "start fast", "end fast", "end slow"]
    assert [r.text for r in bench.results] == ["did slow", "did fast"]


async def test_one_sequential_call_makes_the_whole_batch_sequential():
    bench = Bench(reply(call("look", "a", delay=0.02), call("change", "b")), reply("ok"))
    await bench.run()
    assert bench.log == ["start a", "end a", "start b", "end b"]


# Rule 3: checks before a tool runs


@pytest.mark.parametrize(
    ("bad", "expected"),
    [
        (ToolCall(id="1", name="nope", arguments={}), "no tool named 'nope'"),
        (ToolCall(id="1", name="look", arguments={}), "name: Field required"),
        (ToolCall(id="1", name="look", arguments={}, parse_error="not JSON"), "not JSON"),
        (ToolCall(id="1", name="look", arguments={"name": "crash"}), "RuntimeError: boom"),
    ],
)
async def test_failures_are_results(bad, expected):
    bench = Bench(reply(bad), reply("ok"))
    end = await bench.run()
    assert end.reason == "done"
    assert bench.results[0].is_error
    assert expected in bench.results[0].text


class Deny(Hooks):
    async def before_tool(self, call, tool):
        return "not allowed" if call.name == "change" else None


class BrokenGate(Hooks):
    async def before_tool(self, call, tool):
        raise ValueError("bug in the gate")


@pytest.mark.parametrize("hook", [Deny(), BrokenGate()])
async def test_denied_tools_do_not_run(hook):
    bench = Bench(reply(call("change")), reply("ok"), hooks=[hook])
    await bench.run()
    assert bench.log == []
    assert bench.results[0].is_error


async def test_after_tool_changes_what_the_model_sees():
    class Cap(Hooks):
        async def after_tool(self, call, output):
            return output.model_copy(update={"text": output.text[:3]})

    bench = Bench(reply(call("look")), reply("ok"), hooks=[Cap()])
    await bench.run()
    assert bench.results[0].text == "did"


async def test_after_tool_also_sees_a_tool_that_raised():
    seen = []

    class Log(Hooks):
        async def after_tool(self, call, output):
            seen.append(output.text)
            return output

    bench = Bench(reply(call("look", name="crash")), reply("ok"), hooks=[Log()])
    await bench.run()
    assert seen == ["RuntimeError: boom"] and bench.results[0].is_error


async def test_a_hook_that_raises_becomes_an_error_result():
    class Broken(Hooks):
        async def after_tool(self, call, output):
            raise ValueError("bug in the hook")

    bench = Bench(reply(call("look")), reply("ok"), hooks=[Broken()])
    await bench.run()
    assert bench.results[0].text == "ValueError in Broken: bug in the hook"


# Rule 4: replies that were cut off or refused


async def test_calls_in_a_cut_off_reply_do_not_run():
    bench = Bench(reply(call("change"), stop_reason="length"), reply("ok"))
    end = await bench.run()
    assert bench.log == []
    assert "cut off" in bench.results[0].text
    assert end.reason == "done"


async def test_cut_off_reply_without_calls_asks_for_a_step():
    bench = Bench(reply("thinking a lot", stop_reason="length"), reply(call("look")), reply("ok"))
    end = await bench.run()
    assert end.reason == "done"
    assert bench.log == ["start x", "end x"]
    nudges = [m for m in bench.messages if isinstance(m, UserMessage) and "cut off" in m.text]
    assert len(nudges) == 1


async def test_cut_off_answer_is_not_called_done():
    bench = Bench(*[reply("half an ans", stop_reason="length")] * 3, max_turns=20)
    end = await bench.run()
    assert end.reason == "length"
    assert len(bench.provider.requests) == 3  # the first reply and two asks for a step


async def test_cut_offs_are_counted_only_in_a_row():
    cut = reply("thinking", stop_reason="length")
    bench = Bench(cut, cut, reply(call("look")), cut, cut, reply("ok"))
    end = await bench.run()
    assert end.reason == "done"


async def test_refusal_ends_the_run_without_running_tools():
    bench = Bench(reply(call("change"), stop_reason="refusal"))
    end = await bench.run()
    assert end.reason == "error"
    assert bench.log == []


# Rule 5: overflow and edited history


class Shorten(Hooks):
    async def on_overflow(self, messages):
        return [UserMessage(text="summary"), *messages[-1:]]


async def test_overflow_is_retried_once_with_a_shorter_history():
    bench = Bench(ContextOverflowError("too long"), reply("ok"), hooks=[Shorten()])
    end = await bench.run()
    assert end.reason == "done"
    assert bench.messages[0].text == "summary"


async def test_second_overflow_ends_the_run():
    script = [ContextOverflowError("too long")] * 2
    end = await Bench(*script, hooks=[Shorten()]).run()
    assert (end.reason, end.error) == ("error", "too long")


@pytest.mark.parametrize(("edits", "expected"), [(True, 0), (False, 1)])
async def test_editing_history_removes_thinking(edits, expected):
    """Signed thinking is only valid after the exact history that produced it."""

    class Compact(Hooks):
        async def before_request(self, messages):
            if edits and len(messages) > 1:
                return [UserMessage(text="shorter"), *messages[1:]]
            return messages

    thought = ThinkingBlock(text="hmm", signature="SIG")
    bench = Bench(reply(thought, call("look")), reply("ok"), hooks=[Compact()])
    await bench.run()
    sent = bench.provider.requests[1].messages
    blocks = [b for m in sent if isinstance(m, AssistantMessage) for b in m.content]
    assert Counter(b.type for b in blocks)["thinking"] == expected


# Rule 6: cancellation


@pytest.mark.parametrize("tool", ["look", "change"])
async def test_cancelling_leaves_a_valid_conversation(tool):
    bench = Bench(reply(call(tool, "a", delay=30), call(tool, "b", delay=30)), reply("ok"))
    task = asyncio.create_task(bench.run())
    while not bench.log:  # noqa: ASYNC110
        await asyncio.sleep(0.001)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert bench.events[-1].reason == "cancelled"
    assert len(bench.results) == 2
    assert all("Cancelled" in r.text for r in bench.results)
    end = await bench.run("carry on")
    assert end.reason == "done"


async def test_work_finished_before_cancelling_is_kept():
    bench = Bench(reply(call("change", "a"), call("change", "b", delay=30)))
    task = asyncio.create_task(bench.run())
    while "start b" not in bench.log:  # noqa: ASYNC110
        await asyncio.sleep(0.001)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert [r.text for r in bench.results] == ["did a", "Cancelled before it finished"]


# Rules 7 and 8: limits and provider errors


async def test_turn_limit():
    bench = Bench(*[reply(call("look")) for _ in range(3)], max_turns=3)
    end = await bench.run()
    assert end.reason == "max_turns"
    assert len(bench.provider.requests) == 3


async def test_provider_error_keeps_the_messages():
    bench = Bench(reply(call("look")), TransientError("down"))
    end = await bench.run()
    assert (end.reason, end.error) == ("error", "down")
    assert len(bench.messages) == 3


async def test_queued_messages_keep_the_run_going():
    class Queue(Hooks):
        waiting = [UserMessage(text="and this")]

        async def queued_messages(self):
            waiting, self.waiting = self.waiting, []
            return waiting

    bench = Bench(reply("first"), reply("second"), hooks=[Queue()])
    await bench.run()
    assert [m.text for m in bench.messages] == ["go", "first", "and this", "second"]


async def test_every_tool_start_has_an_end():
    bench = Bench(reply(call("look"), call("look", "crash")), reply("ok"))
    await bench.run()
    assert sum(isinstance(e, ToolEnd) for e in bench.events) == 2
