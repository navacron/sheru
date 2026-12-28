"""The `todo` checklist tool (ablation 006)."""

import asyncio
import json
from pathlib import Path

import pytest
import tiktoken
from sheru_agent import ToolContext, ToolOutput
from sheru_ai import (
    FakeProvider,
    ModelProfile,
    ToolCall,
    ToolResultMessage,
    reply,
)
from sheru_coding import CodingAgent, Todo, TodoArgs

MODEL = ModelProfile(id="fake", context_window=32_768, max_output_tokens=4_096)
CTX = ToolContext(cwd=Path("."), call_id="c", on_update=lambda text: asyncio.sleep(0))


def plan(*steps: tuple[str, str]) -> dict:
    return {"items": [{"step": step, "status": status} for step, status in steps]}


async def send(todo: Todo, arguments: dict) -> ToolOutput:
    return await todo.run(TodoArgs.model_validate(arguments), CTX)


async def test_the_whole_list_is_replaced_each_time():
    todo = Todo()
    first = await send(todo, plan(("Read the tests", "in_progress"), ("Fix the bug", "pending")))
    assert first.text == "Plan, 0 of 2 done:\n[>] Read the tests\n[ ] Fix the bug"
    second = await send(todo, plan(("Read the tests", "done"), ("Fix the bug", "in_progress")))
    assert second.text.startswith("Plan, 1 of 2 done:") and todo.updates == 2
    assert todo.summary() == "1 of 2 done"


async def test_only_one_step_may_be_in_progress():
    todo = Todo()
    await send(todo, plan(("a", "pending")))
    result = await send(todo, plan(("a", "in_progress"), ("b", "in_progress")))
    assert result.is_error and "Only one step" in result.text
    assert [item.step for item in todo.items] == ["a"]  # unchanged


def test_a_list_has_at_most_20_steps():
    with pytest.raises(ValueError):
        TodoArgs.model_validate(plan(*[(f"step {n}", "pending") for n in range(21)]))


async def test_the_plan_comes_back_into_view_after_six_other_calls():
    todo = Todo()
    await send(todo, plan(("Fix the bug", "in_progress"), ("Run the tests", "pending")))
    bash = ToolCall(id="b", name="bash", arguments={"command": "ls"})
    outputs = [await todo.after_tool(bash, ToolOutput(text="ok")) for _ in range(7)]
    assert [o.text for o in outputs[:5]] == ["ok"] * 5
    assert outputs[5].text.startswith("ok\n\n[Plan, 0 of 2 done:\n[>] Fix the bug")
    assert outputs[5].text.endswith("Update it with todo as steps finish.]")
    assert outputs[6].text == "ok" and todo.reminders == 1


async def test_no_reminder_when_the_plan_is_done_or_the_tool_is_off():
    bash = ToolCall(id="b", name="bash", arguments={"command": "ls"})
    done = Todo()
    await send(done, plan(("Fix the bug", "done")))
    off = Todo()
    await send(off, plan(("Fix the bug", "pending")))
    off.on = False
    for todo in (done, off, Todo()):
        for _ in range(10):
            assert (await todo.after_tool(bash, ToolOutput(text="ok"))).text == "ok"


async def test_a_resumed_session_takes_the_plan_from_its_last_good_update():
    good = ToolCall(id="1", name="todo", arguments=plan(("Old step", "done"), ("Next", "pending")))
    bad = ToolCall(id="2", name="todo", arguments=plan(("x", "in_progress"), ("y", "in_progress")))
    messages = [
        reply(good),
        ToolResultMessage(call_id="1", tool_name="todo", text="Plan, 1 of 2 done"),
        reply(bad),
        ToolResultMessage(call_id="2", tool_name="todo", text="Only one", is_error=True),
    ]
    todo = Todo()
    await todo.before_request(messages)
    assert [item.step for item in todo.items] == ["Old step", "Next"]


async def emit(event):
    pass


def test_the_tool_is_off_by_default_and_can_be_switched(tmp_path):
    agent = CodingAgent(FakeProvider(), MODEL, tmp_path, None, emit)
    assert "todo" not in agent.config.tools.names()
    agent.use_todo(True)
    assert "todo" in agent.config.tools.names()
    agent.use_todo(False)
    assert "todo" not in agent.config.tools.names()


@pytest.mark.parametrize("mode", ["ask", "guarded"])
async def test_the_agent_keeps_a_plan_without_asking(tmp_path, mode):
    call = ToolCall(id="t", name="todo", arguments=plan(("Look", "in_progress")))
    provider = FakeProvider(reply(call), reply("Done."))
    agent = CodingAgent(provider, MODEL, tmp_path, None, emit, todo=True, permissions=mode)
    await agent.prompt("go")
    results = [m for m in agent.messages if isinstance(m, ToolResultMessage)]
    assert results[0].text == "Plan, 0 of 1 done:\n[>] Look" and not results[0].is_error


def test_the_tool_costs_under_150_tokens_a_request():
    spec = Todo().tool().spec
    tokens = len(tiktoken.get_encoding("o200k_base").encode(json.dumps(spec.model_dump())))
    assert tokens < 150, tokens


async def test_moving_to_another_branch_takes_that_branchs_plan_or_none():
    todo = Todo()
    await send(todo, plan(("Work on the branch you left", "in_progress")))
    todo.load([])  # an earlier point, before any plan
    assert todo.items == []
    bash = ToolCall(id="b", name="bash", arguments={"command": "ls"})
    for _ in range(10):  # nothing left to remind about
        assert (await todo.after_tool(bash, ToolOutput(text="ok"))).text == "ok"
    kept = ToolCall(id="1", name="todo", arguments=plan(("This branch's step", "pending")))
    todo.load([reply(kept), ToolResultMessage(call_id="1", tool_name="todo", text="Plan")])
    assert [item.step for item in todo.items] == ["This branch's step"]
