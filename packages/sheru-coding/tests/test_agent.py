"""The coding agent end to end, with a scripted model."""

import json

import tiktoken
from sheru_agent import ToolEnd
from sheru_ai import FakeProvider, ModelProfile, ToolCall, reply
from sheru_coding import ApprovalReply, CodingAgent, core_tools, system_prompt

MODEL = ModelProfile(id="fake", context_window=32_768, max_output_tokens=4_096)


def tokens(text: str) -> int:
    return len(tiktoken.get_encoding("o200k_base").encode(text))


def test_fixed_prompt_fits_the_budget(tmp_path):
    """System prompt and the four core tools: at most 1,500 tokens. AGENTS.md is not counted."""
    tools = json.dumps([spec.model_dump() for spec in core_tools().specs()])
    used = tokens(system_prompt(tmp_path, instructions=[])) + tokens(tools)
    assert used <= 1_500, used


def test_prompt_includes_agents_md(tmp_path):
    (tmp_path / "AGENTS.md").write_text("Use tabs.")
    assert "Use tabs." in system_prompt(tmp_path)


def call(name: str, **args) -> ToolCall:
    return ToolCall(id=f"call-{name}", name=name, arguments=args)


async def test_reads_edits_and_tests_a_file(tmp_path):
    (tmp_path / "app.py").write_text("def add(a, b):\n    return a - b\n")
    provider = FakeProvider(
        reply(call("read", path="app.py")),
        reply(call("edit", path="app.py", old="a - b", new="a + b")),
        reply(call("bash", command="python3 -c 'import app; print(app.add(2, 3))'")),
        reply("Fixed add."),
    )
    asked = []

    async def approver(request):
        asked.append(request.summary)
        return ApprovalReply(allow=True)

    events = []

    async def emit(event):
        events.append(event)

    agent = CodingAgent(provider, MODEL, tmp_path, approver, emit)
    end = await agent.prompt("fix add")
    assert end.reason == "done"
    assert (tmp_path / "app.py").read_text() == "def add(a, b):\n    return a + b\n"
    assert asked == ["python3 -c 'import app; print(app.add(2, 3))'"]  # read and edit did not ask
    outputs = [e.output.text for e in events if isinstance(e, ToolEnd)]
    assert outputs[-1].startswith("5\n")


async def test_print_mode_denies_without_hanging(tmp_path):
    provider = FakeProvider(reply(call("bash", command="touch made.txt")), reply("I could not."))

    async def emit(event):
        pass

    agent = CodingAgent(provider, MODEL, tmp_path, None, emit)
    assert (await agent.prompt("go")).reason == "done"
    assert "Denied" in agent.messages[2].text
    assert not (tmp_path / "made.txt").exists()
