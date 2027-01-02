"""The advisor tool: a second model that reads the conversation and only advises."""

from sheru_agent import ToolEnd
from sheru_ai import FakeProvider, ModelProfile, ToolCall, Usage, reply
from sheru_coding import AdvisorChoice, CodingAgent
from sheru_coding.advisor import fit

WORKER = ModelProfile(id="small", context_window=32_768, max_output_tokens=4_096)
ADVISOR = ModelProfile(id="big", context_window=200_000, max_output_tokens=16_384)


def call(name: str, n: int = 0, **args) -> ToolCall:
    return ToolCall(id=f"call-{name}-{n}", name=name, arguments=args)


def agent_with(tmp_path, worker, advisor, **choice):
    events = []

    async def emit(event):
        events.append(event)

    agent = CodingAgent(
        worker, WORKER, tmp_path, None, emit, advisor=AdvisorChoice(advisor, ADVISOR, **choice)
    )
    return agent, events


async def test_the_advisor_reads_the_transcript_and_has_no_tools(tmp_path):
    (tmp_path / "app.py").write_text("def add(a, b):\n    return a - b\n")
    worker = FakeProvider(
        reply(call("read", path="app.py")),
        reply(call("advisor", question="Where is the bug?")),
        reply("It subtracts; I will fix it."),
    )
    advice = reply("The bug is `a - b` in app.py: it should add.")
    advice.usage = Usage(input_tokens=900, output_tokens=40, cost_usd=0.002)
    advisor = FakeProvider(advice)
    agent, events = agent_with(tmp_path, worker, advisor)
    await agent.prompt("fix add in app.py")

    sent = advisor.requests[0]
    assert sent.tools == [] and sent.model.id == "big"
    text = sent.messages[0].text
    assert "fix add in app.py" in text and "return a - b" in text  # the task and the read result
    assert "Where is the bug?" in text
    results = [e.output for e in events if isinstance(e, ToolEnd)]
    assert results[-1].text.startswith("The bug is `a - b`")
    assert results[-1].details["usage"]["input_tokens"] == 900
    assert agent.advisor.usage.input_tokens == 900 and agent.advisor.usage.cost_usd == 0.002
    # The working model was told about the tool, and it is listed after the core tools.
    assert "`advisor` tool" in worker.requests[0].system
    assert [t.name for t in worker.requests[0].tools][-1] == "advisor"


async def test_calls_are_limited_per_message(tmp_path):
    worker = FakeProvider(
        reply(call("advisor", 1)),
        reply(call("advisor", 2)),
        reply("done"),
        reply(call("advisor", 3)),
        reply("done again"),
    )
    advisor = FakeProvider(reply("Advice one."), reply("Advice two."))
    agent, events = agent_with(tmp_path, worker, advisor, max_calls=1)
    await agent.prompt("first")
    texts = [e.output.text for e in events if isinstance(e, ToolEnd)]
    assert texts[0] == "Advice one." and "already asked 1 times" in texts[1]
    await agent.prompt("second")  # a new message: the limit starts again
    assert [e.output.text for e in events if isinstance(e, ToolEnd)][-1] == "Advice two."
    assert len(advisor.requests) == 2


async def test_a_refusal_is_asked_once_and_sends_nothing(tmp_path):
    asked = []

    async def confirm():
        asked.append(1)
        return False

    worker = FakeProvider(reply(call("advisor", 1)), reply(call("advisor", 2)), reply("ok"))
    advisor = FakeProvider()
    agent, events = agent_with(tmp_path, worker, advisor, confirm=confirm)
    await agent.prompt("go")
    outputs = [e.output for e in events if isinstance(e, ToolEnd)]
    assert asked == [1] and advisor.requests == []
    assert outputs[0].is_error and "did not allow" in outputs[0].text
    # Refused: the next request no longer offers the tool or its prompt lines.
    first, second = worker.requests[0], worker.requests[1]
    assert "advisor" in [t.name for t in first.tools] and "`advisor` tool" in first.system
    assert "advisor" not in [t.name for t in second.tools]
    assert "`advisor` tool" not in second.system
    assert outputs[1].is_error  # a call the model makes anyway is an unknown tool


async def test_off_takes_the_tool_away_and_on_brings_it_back(tmp_path):
    worker = FakeProvider(reply("a"), reply("b"))
    agent, _ = agent_with(tmp_path, worker, FakeProvider())
    agent.use_advisor(False)
    await agent.prompt("one")
    agent.use_advisor(True)
    await agent.prompt("two")
    off, on = worker.requests
    assert "advisor" not in [t.name for t in off.tools] and "`advisor` tool" not in off.system
    assert "advisor" in [t.name for t in on.tools] and "`advisor` tool" in on.system
    assert dict(agent.context_parts()).get("Advisor")  # /context counts it again


async def test_without_an_advisor_nothing_changes(tmp_path):
    async def emit(event):
        pass

    plain = FakeProvider(reply("hi"))
    await CodingAgent(plain, WORKER, tmp_path, None, emit).prompt("hello")
    request = plain.requests[0]
    assert "`advisor` tool" not in request.system  # the folder name may contain "advisor"
    assert "advisor" not in [t.name for t in request.tools]


def test_a_long_transcript_keeps_the_task_and_the_newest_part():
    text = "TASK " + "x" * 50_000 + " NEWEST"
    cut = fit(text, 10_000)
    assert cut.startswith("TASK") and cut.endswith("NEWEST") and len(cut) < 10_100


async def test_turned_off_is_not_a_refusal(tmp_path):
    worker = FakeProvider(
        reply(call("advisor", 1)), reply("ok"), reply(call("advisor", 2)), reply("ok")
    )
    advisor = FakeProvider(reply("Advice."))
    agent, events = agent_with(tmp_path, worker, advisor)
    agent.advisor.enabled = False
    await agent.prompt("one")
    agent.advisor.enabled = True
    await agent.prompt("two")
    texts = [e.output.text for e in events if isinstance(e, ToolEnd)]
    assert "turned the advisor off" in texts[0] and "do not call it again" not in texts[0]
    assert texts[1] == "Advice."


async def test_turning_a_tool_off_does_not_forget_what_was_read(tmp_path):
    import os

    app = tmp_path / "app.py"
    app.write_text("one\n")
    worker = FakeProvider(
        reply(call("read", path="app.py")),
        reply("read it"),
        reply(call("write", 1, path="app.py", content="mine\n")),
        reply("done"),
    )
    agent, events = agent_with(tmp_path, worker, FakeProvider())
    await agent.prompt("read app.py")
    agent.use_advisor(False)  # rebuilds the tools, as /mcp, /todo and /model do
    app.write_text("changed by someone else\n")
    stat = app.stat()
    os.utime(app, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000))  # a different mtime
    await agent.prompt("write app.py")
    written = [e.output for e in events if isinstance(e, ToolEnd)][-1]
    assert written.is_error and "changed on disk since you last read it" in written.text
    assert app.read_text() == "changed by someone else\n"


async def test_the_model_chooses_the_files_history_and_length_it_sends(tmp_path):
    (tmp_path / "BRIEF.md").write_text("Build a lion game with three animals.\n")
    (tmp_path / "game.ts").write_text("export const animals = ['zebra'];\n")
    (tmp_path / ".env").write_text("KEY=secret\n")
    worker = FakeProvider(
        reply(call("bash", command="echo early-output")),
        reply(
            call(
                "advisor",
                question="Review my game against the brief.",
                files=["BRIEF.md", "game.ts", ".env", "../outside.txt", "missing.ts"],
                history="none",
                reply="long",
            )
        ),
        reply(call("advisor", 2, question="Quick check?")),
        reply("done"),
    )
    advisor = FakeProvider(reply("Add two more animals."), reply("Looks fine."))
    agent, events = agent_with(tmp_path, worker, advisor)
    await agent.prompt("make the game")

    review, quick = (r.messages[0].text for r in advisor.requests)
    assert "Build a lion game" in review and "animals = ['zebra']" in review  # as on disk now
    assert "KEY=secret" not in review and "early-output" not in review  # no history asked
    assert "up to about 1,500 words" in review
    assert advisor.requests[0].max_output_tokens == 6_000
    result = [e.output.text for e in events if isinstance(e, ToolEnd)][1]
    assert result.startswith("Add two more animals.")
    assert ".env (outside the project, or may hold secrets)" in result
    assert "../outside.txt" in result and "missing.ts (not a readable file)" in result
    # The defaults: the whole conversation, no files, a short answer.
    assert "early-output" in quick and "# Files" not in quick and "under 300 words" in quick
    assert advisor.requests[1].max_output_tokens == 2_000


async def test_recent_history_keeps_the_task_and_the_newest_part(tmp_path):
    worker = FakeProvider(
        reply(call("write", path="a.txt", content="A" * 15_000)),
        reply(call("write", 1, path="b.txt", content="B" * 15_000)),
        reply(call("bash", 2, command="echo newest")),
        reply(call("advisor", history="recent")),
        reply("ok"),
    )
    advisor = FakeProvider(reply("Fine."))
    agent, _ = agent_with(tmp_path, worker, advisor)
    await agent.prompt("THE TASK")
    text = advisor.requests[0].messages[0].text
    assert "THE TASK" in text and "newest" in text and "characters left out" in text
    assert len(text) < 30_000


def test_a_large_file_is_read_only_at_its_ends(tmp_path):
    from sheru_coding.advisor import attach

    log = tmp_path / "big.log"
    with log.open("w") as out:
        out.write("FIRST LINE\n")
        out.write("x" * 5_000_000)
        out.write("\nLAST LINE\n")
    text, left_out = attach(tmp_path, ["big.log", "src"], 200_000)
    assert "FIRST LINE" in text and "LAST LINE" in text and "bytes left out" in text
    assert len(text) < 70_000 and left_out == ["src (not a readable file)"]
    (tmp_path / "small.txt").write_text("small\n")
    small, full = attach(tmp_path, ["big.log", "small.txt"], 1_000)
    assert full == ["big.log (no room left)"] and "small" in small  # what fits still goes
