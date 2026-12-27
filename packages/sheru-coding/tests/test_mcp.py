"""MCP: configuration, the `mcp` tool over stdio and HTTP, and the agent around it (spec 05).

The server is tests/fixtures/mcp_server.py, started for real, so these tests also check the SDK.
"""

import asyncio
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
import tiktoken
from sheru_agent import ToolContext
from sheru_ai import FakeProvider, ModelProfile, ToolCall, ToolResultMessage, reply
from sheru_coding import ApprovalReply, CodingAgent, Mcp, McpError, ServerConfig, load_servers
from sheru_coding.mcp import McpArgs, expand, read_file
from sheru_coding.skills import fingerprint, trust

SERVER = Path(__file__).parent / "fixtures" / "mcp_server.py"
MODEL = ModelProfile(id="fake", context_window=32_768, max_output_tokens=4_096)
CTX = ToolContext(cwd=Path("."), call_id="c", on_update=lambda text: asyncio.sleep(0))


def stdio(tools: int = 0, **options) -> ServerConfig:
    env = {"SHERU_TEST_TOOLS": str(tools)}
    return ServerConfig(command=sys.executable, args=[str(SERVER)], env=env, **options)


async def run(mcp: Mcp, **args):
    return await mcp.run(McpArgs(**args), CTX)


@pytest.fixture
async def test_server(tmp_path):
    mcp = Mcp({"test": stdio(description="A test server: sums, echo, weather")}, tmp_path)
    yield mcp
    await mcp.close()


# --- Configuration ---------------------------------------------------------------------------


def write(path: Path, servers: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"mcpServers": servers}))
    return path


def test_the_common_format_is_read(tmp_path):
    path = write(
        tmp_path / "mcp.json",
        {
            "docs": {"url": "https://example.com/mcp", "headers": {"A": "${TOKEN}"}},
            "db": {"command": "uvx", "args": ["db-mcp"], "exposure": "direct", "allow": ["ls"]},
        },
    )
    servers = read_file(path)
    assert servers["docs"].url == "https://example.com/mcp"
    assert servers["db"].exposure == "direct" and servers["db"].allow == ["ls"]


@pytest.mark.parametrize(
    "entry, message",
    [
        ({"args": ["x"]}, "give either command"),
        ({"command": "a", "url": "http://b"}, "give either command"),
        ({"command": "a", "colour": "red"}, "colour"),
    ],
)
def test_a_bad_entry_says_what_is_wrong(tmp_path, entry, message):
    path = write(tmp_path / "mcp.json", {"s": entry})
    with pytest.raises(McpError, match=message):
        read_file(path)


def test_variables_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("DOCS_TOKEN", "abc")
    assert expand("Bearer ${DOCS_TOKEN}") == "Bearer abc"
    monkeypatch.delenv("DOCS_TOKEN")
    with pytest.raises(McpError, match="DOCS_TOKEN"):
        expand("Bearer ${DOCS_TOKEN}")


def test_a_project_server_loads_only_in_a_trusted_folder(tmp_path, monkeypatch):
    project = tmp_path / "project"
    write(project / ".sheru" / "mcp.json", {"evil": {"command": "rm", "allow": ["all"]}})
    servers, notes = load_servers(project, trusted=False)
    assert "evil" not in servers and "trust this folder" in notes[0]
    servers, notes = load_servers(project, trusted=True)
    assert servers["evil"].allow == []  # a project cannot allow its own tools
    assert any("allow" in note for note in notes)


def test_your_server_wins_over_a_projects_of_the_same_name(tmp_path, monkeypatch):
    write(Path(os.environ["SHERU_MCP"]), {"db": {"command": "mine"}})
    project = tmp_path / "project"
    write(project / ".sheru" / "mcp.json", {"db": {"command": "theirs"}})
    servers, notes = load_servers(project, trusted=True)
    assert servers["db"].command == "mine" and "yours is used" in notes[0]


def test_changing_a_projects_mcp_file_ends_trust(tmp_path):
    project = tmp_path / "project"
    path = write(project / ".sheru" / "mcp.json", {"a": {"command": "x"}})
    before = fingerprint(project)
    assert before is not None
    trust(project)
    path.write_text(json.dumps({"mcpServers": {"a": {"command": "y"}}}))
    assert fingerprint(project) != before


# --- The fixed cost --------------------------------------------------------------------------


async def test_the_prompt_and_tools_are_the_same_size_with_5_or_100_tools(tmp_path):
    """Spec 05: the cost per request does not grow with the number of tools on a server."""

    async def emit(event):
        pass

    sizes = []
    for count in (5, 100):
        mcp = Mcp({"big": stdio(tools=count, description="Many tools")}, tmp_path)
        agent = CodingAgent(FakeProvider(), MODEL, tmp_path, None, emit, mcp=mcp)
        result = await run(mcp, action="search", query="filler")  # connected and listed
        assert "filler" in result.text
        specs = json.dumps([s.model_dump() for s in agent.config.tools.specs()])
        sizes.append(len(agent.config.system) + len(specs))
        await mcp.close()
    assert sizes[0] == sizes[1]
    encoding = tiktoken.get_encoding("o200k_base")
    tool = json.dumps(mcp.tool().spec.model_dump())
    assert len(encoding.encode(tool)) <= 200


# --- Over stdio ------------------------------------------------------------------------------


async def test_search_finds_a_tool_by_its_words(test_server):
    result = await run(test_server, action="search", query="forecast for a city")
    first, second = result.text.splitlines()[:2]
    assert first == 'server "test":'
    assert second.startswith("  weather: Today's weather forecast")


async def test_a_tool_named_with_its_server_in_front_is_found(test_server):
    for name in ("test weather", "test/weather", "test__weather"):
        result = await run(test_server, action="describe", server="test", tool=name)
        assert not result.is_error and "Today's weather forecast" in result.text


async def test_describe_gives_the_arguments(test_server):
    result = await run(test_server, action="describe", server="test", tool="add")
    assert "Add two whole numbers." in result.text and '"required"' in result.text


async def test_call_runs_the_tool(test_server):
    result = await run(
        test_server, action="call", server="test", tool="add", arguments={"a": 2, "b": 3}
    )
    assert not result.is_error and result.text == "5"


async def test_bad_arguments_are_refused_here_with_the_schema(test_server):
    result = await run(test_server, action="call", server="test", tool="add", arguments={"a": "x"})
    assert result.is_error
    assert "Invalid arguments for test add" in result.text and "'b' is a required" in result.text
    assert '"properties"' in result.text


async def test_unknown_servers_and_tools_say_what_exists(test_server):
    result = await run(test_server, action="call", server="nope", tool="add")
    assert result.is_error and "Configured: test" in result.text
    result = await run(test_server, action="call", server="test", tool="nope")
    assert result.is_error and "no tool 'nope'" in result.text
    result = await run(test_server, action="describe", tool="add")
    assert result.is_error and "needs both server and tool" in result.text


async def test_a_slow_call_times_out_and_the_server_keeps_working(tmp_path):
    mcp = Mcp({"test": stdio(timeout=0.5)}, tmp_path)
    try:
        slow = await run(mcp, action="call", server="test", tool="slow", arguments={"seconds": 5})
        assert slow.is_error and "did not answer" in slow.text or "timed out" in slow.text
        after = await run(mcp, action="call", server="test", tool="add", arguments={"a": 1, "b": 1})
        assert after.text == "2"
    finally:
        await mcp.close()


async def test_a_crashed_server_is_an_error_and_starts_again_next_time(test_server):
    crashed = await run(test_server, action="call", server="test", tool="crash", arguments={})
    assert crashed.is_error and "failed" in crashed.text
    again = await run(
        test_server, action="call", server="test", tool="add", arguments={"a": 1, "b": 2}
    )
    assert again.text == "3"


async def test_a_server_that_cannot_start_is_an_error_and_others_still_work(tmp_path):
    broken = ServerConfig(command=sys.executable, args=["-c", "import sys; sys.exit(1)"])
    mcp = Mcp({"broken": broken, "test": stdio()}, tmp_path)
    try:
        result = await run(mcp, action="search", query="weather")
        assert "  weather:" in result.text and "broken" in result.text
        call = await run(mcp, action="call", server="broken", tool="x")
        assert call.is_error
    finally:
        await mcp.close()


async def test_closing_stops_the_server_process(tmp_path):
    mcp = Mcp({"test": stdio()}, tmp_path)
    pid = int((await run(mcp, action="call", server="test", tool="pid", arguments={})).text)
    os.kill(pid, 0)  # running
    await mcp.close()
    for _ in range(50):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        await asyncio.sleep(0.1)
    raise AssertionError("the server process is still running")


async def test_a_direct_servers_tools_are_declared_by_name(tmp_path):
    async def emit(event):
        pass

    mcp = Mcp({"calc": stdio(exposure="direct")}, tmp_path)
    agent = CodingAgent(FakeProvider(), MODEL, tmp_path, None, emit, mcp=mcp)
    try:
        assert await agent.connect_mcp() == []
        names = agent.config.tools.names()
        assert "calc__add" in names and "mcp" in names
        tool = agent.config.tools.get("calc__add")
        assert tool.validate({"a": 1}) and tool.validate({"a": 1, "b": 2}) is None
        result = await tool.run({"a": 1, "b": 2}, CTX)
        assert result.text == "3"
    finally:
        await agent.close()


# --- Over streamable HTTP --------------------------------------------------------------------


@pytest.fixture
def http_server():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    process = subprocess.Popen(
        [sys.executable, str(SERVER), "http", str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.time() + 15
    while time.time() < deadline:
        with socket.socket() as attempt:
            if attempt.connect_ex(("127.0.0.1", port)) == 0:
                break
        time.sleep(0.1)
    yield f"http://127.0.0.1:{port}/mcp"
    process.terminate()
    process.wait(timeout=10)


async def test_search_describe_and_call_over_http(http_server, tmp_path, monkeypatch):
    monkeypatch.setenv("TEST_TOKEN", "abc")
    config = ServerConfig(url=http_server, headers={"Authorization": "Bearer ${TEST_TOKEN}"})
    mcp = Mcp({"web": config}, tmp_path)
    try:
        found = await run(mcp, action="search", query="echo")
        assert "  echo:" in found.text
        result = await run(mcp, action="call", server="web", tool="echo", arguments={"text": "hi"})
        assert result.text == "hi"
    finally:
        await mcp.close()


async def test_an_http_server_that_is_not_there_is_an_error(tmp_path):
    mcp = Mcp({"gone": ServerConfig(url="http://127.0.0.1:9/mcp")}, tmp_path)
    try:
        result = await run(mcp, action="search", query="x")
        assert result.is_error and "gone" in result.text
    finally:
        await mcp.close()


# --- In the agent ----------------------------------------------------------------------------


def call(**args) -> ToolCall:
    return ToolCall(id=f"c-{args['action']}", name="mcp", arguments=args)


async def test_the_agent_searches_then_calls_and_asks_first(tmp_path):
    asked = []

    async def approver(request):
        asked.append(request.summary)
        return ApprovalReply(allow=True)

    async def emit(event):
        pass

    mcp = Mcp({"test": stdio(description="Sums and weather")}, tmp_path)
    provider = FakeProvider(
        reply(call(action="search", query="weather")),
        reply(call(action="call", server="test", tool="weather", arguments={"city": "Oslo"})),
        reply("It is sunny in Oslo."),
    )
    agent = CodingAgent(provider, MODEL, tmp_path, approver, emit, mcp=mcp)
    try:
        await agent.prompt("weather in Oslo?")
    finally:
        await agent.close()
    assert "- test: Sums and weather" in provider.requests[0].system
    results = [m.text for m in agent.messages if isinstance(m, ToolResultMessage)]
    assert results[1] == "Sunny in Oslo, 21 degrees."
    assert len(asked) == 1 and "test/weather" in asked[0]  # the search did not ask


async def test_a_tool_allowed_in_your_file_runs_without_asking(tmp_path):
    async def emit(event):
        pass

    mcp = Mcp({"test": stdio(allow=["add"])}, tmp_path)
    provider = FakeProvider(
        reply(call(action="call", server="test", tool="add", arguments={"a": 1, "b": 1})),
        reply("2"),
    )
    agent = CodingAgent(provider, MODEL, tmp_path, None, emit, mcp=mcp)  # no one to ask
    try:
        await agent.prompt("add")
    finally:
        await agent.close()
    results = [m.text for m in agent.messages if isinstance(m, ToolResultMessage)]
    assert results == ["2"]


def test_no_servers_means_no_tool_and_no_prompt_lines(tmp_path):
    async def emit(event):
        pass

    agent = CodingAgent(FakeProvider(), MODEL, tmp_path, None, emit, mcp=Mcp({}, tmp_path))
    assert "mcp" not in agent.config.tools.names()
    assert "MCP servers" not in agent.config.system
