"""The context manager: caps, elision and summaries, with a scripted model."""

from pathlib import Path

from sheru_agent import HistoryReplaced, Notice
from sheru_ai import (
    AssistantMessage,
    ModelProfile,
    ToolCall,
    ToolResultMessage,
    Usage,
    UserMessage,
)
from sheru_ai.fake import FakeProvider, reply
from sheru_coding import Budget, CodingAgent, ContextManager, elide, estimate
from sheru_coding.context import SUMMARY_HEADER, recent_start

LOCAL = ModelProfile(id="m", context_window=32_768, max_output_tokens=4_096)
SMALL = ModelProfile(id="m", context_window=4_000, max_output_tokens=500)
SUMMARY = "## Goal\nFix the bug\n## Done\nRead app.py"


def turn(n: int, text_size: int = 4_000) -> list:
    """One tool call and its large result."""
    call = ToolCall(id=f"c{n}", name="read", arguments={"path": f"f{n}.py"})
    asked = AssistantMessage(content=[call], stop_reason="tool_calls", model="m")
    return [asked, ToolResultMessage(call_id=f"c{n}", tool_name="read", text="x\n" * text_size)]


def conversation(turns: int, text_size: int = 4_000) -> list:
    return [UserMessage(text="fix the bug"), *(m for n in range(turns) for m in turn(n, text_size))]


def long_chat() -> list:
    """Too long for SMALL even after elision: many turns, each with a modest result."""
    return conversation(80, text_size=300)


def test_the_budget_for_a_32k_local_model():
    budget = Budget(32_768, 4_096)
    assert (budget.reserve, budget.usable, budget.recent) == (4_096, 28_672, 9_557)
    assert budget.result_chars == 28_672 // 8 * 4


def test_the_estimate_trusts_the_last_reported_usage_then_counts_characters():
    used = reply("ok")
    used.usage = Usage(input_tokens=100, cache_read_tokens=900, output_tokens=10)
    messages = [UserMessage(text="hi"), used, UserMessage(text="x" * 400)]
    assert estimate(messages, fixed=50) == 1_010 + 100 + 4
    assert estimate(messages, fixed=50, trust_usage=False) > 50


def test_old_results_become_one_line_and_recent_ones_stay():
    messages = conversation(6)
    shorter = elide(messages, keep=3_000)
    results = [m for m in shorter if isinstance(m, ToolResultMessage)]
    assert results[0].text == "[read f0.py: 4001 lines elided]"
    assert results[-1].text == messages[-1].text  # the newest is kept
    assert len(shorter) == len(messages)  # every call still has its result


def test_the_recent_part_never_starts_with_a_result():
    messages = conversation(4)
    for keep in range(0, 20_000, 500):
        start = recent_start(messages, keep)
        assert start < len(messages) and not isinstance(messages[start], ToolResultMessage)


def test_the_newest_results_are_never_elided_however_large():
    messages = conversation(3, text_size=50_000)
    assert elide(messages, keep=1_000)[-1].text == messages[-1].text


async def test_a_long_command_keeps_the_end_of_its_output():
    manager = ContextManager(FakeProvider(), SMALL, fixed=100)
    call = ToolCall(id="c", name="bash", arguments={"command": "make"})
    output = await manager.after_tool(call, _output("start " * 2_000 + "ERROR at the end"))
    assert output.text.endswith("ERROR at the end") and "characters cut" in output.text


async def test_nothing_changes_while_the_conversation_fits():
    manager = ContextManager(FakeProvider(), LOCAL, fixed=500)
    messages = conversation(2)
    assert await manager.before_request(messages) is messages


async def test_too_long_means_elide_then_summarize():
    provider = FakeProvider(reply(SUMMARY))
    notes: list[str] = []
    manager = ContextManager(provider, SMALL, fixed=100, notify=_collect(notes))
    shorter = await manager.before_request(long_chat())
    assert isinstance(shorter[0], UserMessage) and shorter[0].text.startswith(SUMMARY_HEADER)
    assert SUMMARY in shorter[0].text
    assert estimate(shorter, 100, trust_usage=False) < manager.budget.usable
    assert "fix the bug" in provider.requests[0].messages[0].text  # the summarizer saw the goal
    assert any("elided" in n for n in notes) and any("summarized" in n for n in notes)


async def test_a_cut_off_summary_is_discarded():
    provider = FakeProvider(reply("## Goal\nFix", stop_reason="length"))
    manager = ContextManager(provider, SMALL, fixed=100)
    shorter = await manager.before_request(long_chat())
    assert not any(isinstance(m, UserMessage) and SUMMARY_HEADER in m.text for m in shorter)
    assert len(shorter) == len(long_chat())  # elided, but nothing removed


async def test_a_later_compaction_updates_the_earlier_summary():
    provider = FakeProvider(reply(SUMMARY), reply(SUMMARY + "\nAnd more"))
    manager = ContextManager(provider, SMALL, fixed=100)
    first = await manager.before_request(long_chat())
    second = await manager.before_request([*first, *long_chat()[1:]])
    assert "# Earlier summary" in provider.requests[1].messages[0].text
    assert "And more" in second[0].text


async def test_summaries_can_be_turned_off():
    manager = ContextManager(FakeProvider(), SMALL, fixed=100, summaries=False)
    shorter = await manager.before_request(long_chat())
    assert not isinstance(shorter[0], UserMessage) or SUMMARY_HEADER not in shorter[0].text


async def test_the_agent_compacts_a_long_conversation_and_says_so(tmp_path: Path):
    events: list = []

    async def emit(event) -> None:
        events.append(event)

    provider = FakeProvider(reply(SUMMARY), reply("done"))
    agent = CodingAgent(provider, SMALL, tmp_path, None, emit, system="Be brief.")
    agent.messages = long_chat()  # as if earlier turns had happened
    end = await agent.prompt("continue")
    assert end.reason == "done"
    assert any(isinstance(e, HistoryReplaced) for e in events)
    assert any(isinstance(e, Notice) and "summarized" in e.text for e in events)
    assert agent.messages[0].text.startswith(SUMMARY_HEADER)


def _output(text: str):
    from sheru_agent import ToolOutput

    return ToolOutput(text=text)


def _collect(notes: list[str]):
    async def notify(text: str) -> None:
        notes.append(text)

    return notify


async def test_a_shortened_conversation_is_not_shortened_again_at_the_next_request():
    """Kept replies still carry the provider's count of the long history. Trusting it would
    summarize at every request; FakeProvider fails if asked a second time."""
    messages = long_chat()
    big = reply("ok")
    big.usage = Usage(input_tokens=SMALL.context_window)  # as the server counted it
    messages.append(big)
    manager = ContextManager(FakeProvider(reply(SUMMARY)), SMALL, fixed=100)
    shorter = await manager.before_request(messages)
    assert await manager.before_request(shorter) is shorter


def test_results_the_model_has_answered_can_be_elided_even_if_they_are_the_last():
    messages = conversation(1, text_size=50_000)
    messages += [reply("Read it."), UserMessage(text="thanks, now this")]
    assert elide(messages, keep=1_000)[2].text.startswith("[read f0.py")


async def test_too_long_with_nothing_to_elide_does_not_crash():
    """One result too large for the window, and the newest is never elided: shorten found
    nothing to elide and then read a variable it had not set (ablation 005b, regex-log)."""
    provider = FakeProvider(reply(SUMMARY))
    manager = ContextManager(provider, SMALL, fixed=100)
    messages = conversation(1, text_size=8_000)
    assert estimate(messages, 100) > manager.budget.usable
    assert elide(messages, manager.budget.recent) == messages
    shorter = await manager.before_request(messages)
    assert shorter[0].text.startswith(SUMMARY_HEADER)  # what came before it is summarized
    assert shorter[-1] == messages[-1]  # and the newest result is kept whole


def writes(turns: int, chars: int = 3_000) -> list:
    """Turns whose bulk is in the calls, as when the model writes files: elision frees little."""
    messages: list = [UserMessage(text="render the scene")]
    for n in range(turns):
        call = ToolCall(id=f"w{n}", name="write", arguments={"path": "a.c", "content": "y" * chars})
        messages.append(AssistantMessage(content=[call], stop_reason="tool_calls", model="m"))
        messages.append(ToolResultMessage(call_id=f"w{n}", tool_name="write", text="ok"))
    return messages


async def test_sizes_are_scaled_by_what_the_server_counted():
    """Tier 1b, path-tracing: characters guessed 19k where the server counted 29k, so elision
    seemed enough, the next request was too long again, and the cache was lost every second
    turn. With the server's ratio the manager sees that elision is not enough, and summarizes."""
    messages = writes(20)
    last = reply("Wrote it.")
    last.usage = Usage(input_tokens=28_800, output_tokens=100)
    messages.append(last)
    messages.append(UserMessage(text="it still fails"))
    guessed = estimate(messages[:-1], 500, trust_usage=False)
    assert guessed < Budget(32_768, 4_096).summarize_above  # unscaled, no summary would come
    manager = ContextManager(FakeProvider(reply(SUMMARY)), LOCAL, fixed=500)
    shorter = await manager.before_request(messages)
    assert manager.ratio > 1.5
    assert shorter[0].text.startswith(SUMMARY_HEADER)
    assert manager.guess(shorter) < manager.budget.summarize_above


def test_the_ratio_is_never_below_one_or_learned_from_a_tiny_sample():
    manager = ContextManager(FakeProvider(), LOCAL, fixed=500)
    small = reply("hi")
    small.usage = Usage(input_tokens=5_000)
    manager.learn([UserMessage(text="x"), small])
    assert manager.ratio == 1.0
    messages = conversation(4)
    low = reply("ok")
    low.usage = Usage(input_tokens=10)
    manager.learn([*messages, low])
    assert manager.ratio == 1.0


async def test_a_cut_result_is_kept_whole_in_a_file(tmp_path: Path):
    manager = ContextManager(FakeProvider(), LOCAL, fixed=500, spill=tmp_path)
    call = ToolCall(id="call_1", name="bash", arguments={"command": "make"})
    whole = "line\n" * 20_000 + "ERROR at the end"
    output = await manager.after_tool(call, _output(whole))
    (path,) = tmp_path.glob("sheru-bash-call1-*.txt")  # noqa: ASYNC240
    assert f"the whole output is in {path}" in output.text
    assert path.read_text() == whole  # noqa: ASYNC240
    assert path.stat().st_mode & 0o777 == 0o600  # noqa: ASYNC240


async def test_a_short_result_writes_no_file(tmp_path: Path):
    manager = ContextManager(FakeProvider(), LOCAL, fixed=500, spill=tmp_path)
    call = ToolCall(id="c", name="bash", arguments={"command": "ls"})
    assert (await manager.after_tool(call, _output("a b"))).text == "a b"
    assert not any(tmp_path.iterdir())  # noqa: ASYNC240
