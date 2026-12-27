"""Subagents: the `task` tool, with a scripted model (spec 05's acceptance tests).

Parent and children share one FakeProvider, so a script lists the parent's replies and its
children's in the order the requests are made.
"""

import json

import pytest
import tiktoken
from sheru_agent import MessageAdded, ToolEnd, TurnEnd
from sheru_ai import (
    AssistantMessage,
    FakeProvider,
    ModelProfile,
    ToolCall,
    ToolResultMessage,
    reply,
)
from sheru_coding import ApprovalReply, CodingAgent, core_tools, system_prompt

MODEL = ModelProfile(id="fake", context_window=32_768, max_output_tokens=4_096)


def call(name: str, id: str = "", **args) -> ToolCall:
    return ToolCall(id=id or f"call-{name}", name=name, arguments=args)


def task(agent: str, prompt: str, id: str = "t1") -> ToolCall:
    return call("task", id=id, agent=agent, prompt=prompt)


def agent_for(tmp_path, provider, approver=None, events=None, **options) -> CodingAgent:
    async def emit(event):
        if events is not None:
            events.append(event)

    return CodingAgent(provider, MODEL, tmp_path, approver, emit, subagents=True, **options)


def results(messages) -> list[ToolResultMessage]:
    return [m for m in messages if isinstance(m, ToolResultMessage)]


def test_task_is_off_unless_asked_for(tmp_path):
    async def emit(event):
        pass

    plain = CodingAgent(FakeProvider(), MODEL, tmp_path, None, emit)
    assert "task" not in plain.config.tools.names()
    assert "task" in agent_for(tmp_path, FakeProvider()).config.tools.names()


def test_the_task_tool_is_small():
    """The fixed prompt with the task tool still fits spec 01's budget of 1,500 tokens."""
    agent = agent_for(__import__("pathlib").Path("/tmp"), FakeProvider())
    specs = json.dumps([spec.model_dump() for spec in agent.config.tools.specs()])
    encoding = tiktoken.get_encoding("o200k_base")
    task_spec = json.dumps(agent.config.tools.get("task").spec.model_dump())
    assert len(encoding.encode(task_spec)) <= 250
    prompt = system_prompt(agent.config.cwd, instructions=[])
    assert len(encoding.encode(prompt)) + len(encoding.encode(specs)) <= 1_500


async def test_the_parent_sees_one_result_and_the_child_sees_only_the_task(tmp_path):
    (tmp_path / "app.py").write_text("def main():\n    print('hi')\n")
    provider = FakeProvider(
        reply(task("explore", "Where is main defined?")),  # parent
        reply(call("read", path="app.py")),  # child
        reply(call("bash", id="x", command="rg -n main")),  # child
        reply("main is in app.py, line 1."),  # child's answer
        reply("It is in app.py."),  # parent
    )
    agent = agent_for(tmp_path, provider)
    agent.messages = []
    end = await agent.prompt("find main")
    assert end.reason == "done"
    [result] = results(agent.messages)  # the child's reads stay out of the parent
    assert result.tool_name == "task" and result.text == "main is in app.py, line 1."
    child_first = provider.requests[1]
    assert [m.role for m in child_first.messages] == ["user"]
    assert child_first.messages[0].text == "Where is main defined?"  # not "find main"
    assert "exploring this project for another agent" in child_first.system
    assert {spec.name for spec in child_first.tools} == {"read", "bash"}  # and no task: one level


async def test_explore_cannot_change_anything_even_in_yolo(tmp_path):
    asked = []

    async def approver(request):
        asked.append(request)
        return ApprovalReply(allow=True)

    tries = [
        "echo hi > out.txt",  # redirection is a write
        "touch out.txt",
        "rm -rf src",
        'python3 -c \'open("out.txt", "w")\'',
        "git commit -am x",
    ]
    script = [reply(task("explore", "look"))]
    script += [reply(call("bash", id=f"b{i}", command=c)) for i, c in enumerate(tries)]
    script += [reply(call("write", id="w", path="out.txt", content="x"))]
    script += [reply(call("read", id="r", path="/etc/hosts"))]  # outside the project asks
    script += [reply("I could not change anything."), reply("ok")]
    provider = FakeProvider(*script)
    (tmp_path / "src").mkdir()
    agent = agent_for(tmp_path, provider, approver, yolo=True)
    await agent.prompt("go")
    assert not asked  # denied without asking
    assert not (tmp_path / "out.txt").exists() and (tmp_path / "src").is_dir()
    child_results = [m for r in provider.requests[2:] for m in r.messages[-1:]]
    denied = [m for m in child_results if isinstance(m, ToolResultMessage) and m.is_error]
    assert len(denied) == len(tries) + 2
    assert all("Denied" in m.text or "no tool named 'write'" in m.text for m in denied)


async def test_explore_does_not_read_secrets(tmp_path):
    (tmp_path / ".env").write_text("TOKEN=secret-value")
    provider = FakeProvider(
        reply(task("explore", "read the env")),
        reply(call("read", path=".env")),
        reply(call("bash", id="b", command="cat .env")),
        reply("Not allowed."),
        reply("ok"),
    )
    agent = agent_for(tmp_path, provider)
    await agent.prompt("go")
    sent = json.dumps([r.model_dump() for r in provider.requests])
    assert "secret-value" not in sent


async def test_a_worker_asks_through_the_parents_approver(tmp_path):
    asked = []

    async def approver(request):
        asked.append(request.summary)
        return ApprovalReply(allow=True)

    provider = FakeProvider(
        reply(task("worker", "Create notes.txt saying hi")),
        reply(call("write", path="notes.txt", content="hi\n")),
        reply(call("bash", id="b", command="rm notes.txt.bak")),  # guarded: rm asks
        reply("Created notes.txt."),
        reply("Done."),
    )
    agent = agent_for(tmp_path, provider, approver)
    await agent.prompt("go")
    assert (tmp_path / "notes.txt").read_text() == "hi\n"
    assert asked == ["rm notes.txt.bak"]  # writing in the project did not ask; rm did


async def test_a_worker_with_no_one_to_ask_is_denied(tmp_path):
    provider = FakeProvider(
        reply(task("worker", "delete build")),
        reply(call("bash", command="rm -rf build")),
        reply("I was not allowed to."),
        reply("ok"),
    )
    (tmp_path / "build").mkdir()
    agent = agent_for(tmp_path, provider, None)  # print mode: no approver
    await agent.prompt("go")
    assert (tmp_path / "build").is_dir()


def test_explore_may_run_alongside_others_and_a_worker_may_not(tmp_path):
    tool = agent_for(tmp_path, FakeProvider()).config.tools.get("task")
    assert not tool.is_sequential({"agent": "explore", "prompt": "x"})
    assert tool.is_sequential({"agent": "worker", "prompt": "x"})


async def test_two_explore_tasks_in_one_reply_both_answer(tmp_path):
    provider = FakeProvider(
        reply(task("explore", "first", id="a"), task("explore", "second", id="b")),
        reply("answer A"),
        reply("answer B"),
        reply("Both done."),
    )
    agent = agent_for(tmp_path, provider)
    await agent.prompt("go")
    texts = sorted(r.text for r in results(agent.messages))
    assert texts == ["answer A", "answer B"]


async def test_a_child_stops_at_its_turn_limit_with_its_last_words(tmp_path):
    (tmp_path / "a.txt").write_text("a")
    loop = [reply("Still looking.", call("read", id=f"r{i}", path="a.txt")) for i in range(3)]
    provider = FakeProvider(reply(task("explore", "look forever")), *loop, reply("Gave up."))
    agent = agent_for(tmp_path, provider)
    agent.subagents.max_turns = 3
    await agent.prompt("go")
    [result] = results(agent.messages)
    assert result.is_error
    assert "stopped after 3 turns" in result.text and "Still looking." in result.text


async def test_a_long_answer_is_capped(tmp_path):
    provider = FakeProvider(reply(task("explore", "everything")), reply("x" * 20_000), reply("ok"))
    agent = agent_for(tmp_path, provider)
    await agent.prompt("go")
    [result] = results(agent.messages)
    assert len(result.text) < 9_000 and result.text.endswith("[the rest of the answer was cut off]")


async def test_the_parent_total_is_its_own_usage_plus_its_childrens(tmp_path):
    events = []
    provider = FakeProvider(
        reply(task("explore", "look")),
        reply(call("bash", command="ls")),
        reply("found it"),
        reply("done"),
    )
    agent = agent_for(tmp_path, provider, events=events)
    await agent.prompt("go")
    parent = [e.usage for e in events if isinstance(e, TurnEnd)]
    assert sum(u.input_tokens for u in parent) == 20  # two parent turns of 10
    assert agent.subagents.usage.input_tokens == 20  # two child turns of 10
    assert agent.subagents.usage.output_tokens == 10
    assert agent.subagents.tasks == 1
    [end] = [e for e in events if isinstance(e, ToolEnd)]
    assert end.output.details["usage"]["input_tokens"] == 20
    assert end.output.details["subagent"] == "explore"
    # Child events never reach the parent's stream, so a parent session holds only its own.
    added = [e.message for e in events if isinstance(e, MessageAdded)]
    assert not any(isinstance(m, AssistantMessage) and m.text == "found it" for m in added)


async def test_a_child_session_is_recorded_when_asked(tmp_path):
    recorded = {}

    def recorder(kind):
        events = recorded.setdefault(kind, [])

        async def record(event):
            events.append(event)

        return record

    provider = FakeProvider(reply(task("explore", "look")), reply("found it"), reply("done"))
    agent = agent_for(tmp_path, provider, record_child=recorder)
    await agent.prompt("go")
    texts = [e.message.text for e in recorded["explore"] if isinstance(e, MessageAdded)]
    assert texts == ["look", "found it"]


@pytest.mark.parametrize("bad", [{"agent": "boss", "prompt": "x"}, {"agent": "explore"}])
async def test_bad_arguments_are_refused(tmp_path, bad):
    provider = FakeProvider(reply(call("task", **bad)), reply("ok"))
    agent = agent_for(tmp_path, provider)
    await agent.prompt("go")
    [result] = results(agent.messages)
    assert result.is_error and "Invalid arguments for task" in result.text


def test_core_tools_alone_have_no_task():
    assert "task" not in core_tools().names()


async def test_subagents_can_be_turned_on_and_off_in_a_session(tmp_path):
    async def emit(event):
        pass

    provider = FakeProvider(
        reply("plain"), reply(task("explore", "look")), reply("found"), reply("ok"), reply("bye")
    )
    agent = CodingAgent(provider, MODEL, tmp_path, None, emit)
    await agent.prompt("one")
    assert "task" not in [s.name for s in provider.requests[0].tools]
    before = agent.context.fixed
    agent.use_subagents(True)
    assert agent.context.fixed > before  # the tool's description is counted in the budget
    await agent.prompt("two")
    assert "task" in [s.name for s in provider.requests[1].tools]
    assert agent.subagents.tasks == 1
    agent.use_subagents(False)
    await agent.prompt("three")
    assert "task" not in [s.name for s in provider.requests[4].tools]
    assert agent.subagents.tasks == 1  # kept, so the footer still counts what it used
    assert agent.context.fixed == before
