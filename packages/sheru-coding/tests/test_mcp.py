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

import httpx2
import pytest
import tiktoken
from sheru_agent import ToolContext
from sheru_ai import FakeProvider, ModelProfile, ToolCall, ToolResultMessage, reply
from sheru_coding import ApprovalReply, CodingAgent, Mcp, McpError, ServerConfig, load_servers
from sheru_coding.mcp import McpArgs, expand, login, logout, read_file, signed_in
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


def start(mode: str):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    process = subprocess.Popen(
        [sys.executable, str(SERVER), mode, str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.time() + 15
    while time.time() < deadline:
        with socket.socket() as attempt:
            if attempt.connect_ex(("127.0.0.1", port)) == 0:
                break
        time.sleep(0.1)
    return process, f"http://127.0.0.1:{port}/mcp"


@pytest.fixture
def http_server():
    process, url = start("http")
    yield url
    process.terminate()
    process.wait(timeout=10)


@pytest.fixture
def oauth_server():
    process, url = start("oauth")
    yield url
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


# --- Signing in (OAuth) ----------------------------------------------------------------------


async def click_allow(url: str) -> None:
    """The browser: follow the redirects to the authorization server, which approves at once,
    and back to Sheru's callback on this machine. Started, not awaited, as a browser would be."""

    async def visit():
        async with httpx2.AsyncClient(follow_redirects=True, timeout=30) as browser:
            await browser.get(url)

    asyncio.get_running_loop().create_task(visit())


async def test_a_server_that_needs_a_sign_in_says_how(oauth_server, tmp_path):
    mcp = Mcp({"site": ServerConfig(url=oauth_server)}, tmp_path)
    try:
        result = await run(mcp, action="search", query="echo")
        assert result.is_error and "sheru mcp login site" in result.text
    finally:
        await mcp.close()


async def test_signing_in_keeps_tokens_that_later_calls_use(oauth_server, tmp_path):
    config = ServerConfig(url=oauth_server)
    assert await signed_in(config) == ""
    await login(config, open_url=click_allow)
    assert await signed_in(config) == "signed in"
    mcp = Mcp({"site": config}, tmp_path)
    try:
        result = await run(mcp, action="call", server="site", tool="echo", arguments={"text": "hi"})
        assert not result.is_error and result.text == "hi"
    finally:
        await mcp.close()
    assert await logout(config)
    assert await signed_in(config) == "" and not await logout(config)


async def test_a_server_with_its_own_key_header_is_not_signed_in(tmp_path):
    keyed = ServerConfig(url="https://example.com/mcp", headers={"Authorization": "Bearer x"})
    with pytest.raises(McpError, match="no sign-in"):
        await login(keyed)
    assert await signed_in(keyed) == ""


def test_a_disabled_server_is_left_out(tmp_path):
    mcp = Mcp({"on": stdio(), "off": stdio(disabled=True)}, tmp_path)
    assert list(mcp.servers) == ["on"] and "off" not in mcp.prompt_section


def test_switching_mcp_off_and_on_changes_the_prompt_and_tools(tmp_path):
    async def emit(event):
        pass

    mcp = Mcp({"calc": stdio(description="Sums")}, tmp_path)
    agent = CodingAgent(FakeProvider(), MODEL, tmp_path, None, emit, mcp=mcp, mcp_on=False)
    assert "mcp" not in agent.config.tools.names() and "calc" not in agent.config.system
    agent.use_mcp(True)
    assert "mcp" in agent.config.tools.names() and "- calc: Sums" in agent.config.system
    agent.use_mcp(False)
    assert "mcp" not in agent.config.tools.names() and "calc" not in agent.config.system


# --- From review: identities and isolation ---------------------------------------------------


async def test_allowing_a_tool_does_not_allow_a_direct_tool_with_the_same_joined_name(tmp_path):
    """docs + read__all and docs__read + all both join to docs__read__all."""
    from sheru_coding import Permissions

    mcp = Mcp(
        {"docs": stdio(allow=["read__all"]), "docs__read": stdio(exposure="direct")}, tmp_path
    )
    hook = Permissions(tmp_path, None)
    hook.always.update(mcp.allowed())
    hook.direct_keys = {"docs__read__all": "mcp:docs__read/all"}
    joined = ToolCall(id="c", name="docs__read__all", arguments={})
    assert "Denied" in await hook.before_tool(joined, None)  # it asks, and no one can say yes
    allowed = ToolCall(
        id="d", name="mcp", arguments={"action": "call", "server": "docs", "tool": "read__all"}
    )
    assert await hook.before_tool(allowed, None) is None


async def test_two_direct_tools_with_one_name_keep_only_the_first(tmp_path):
    from mcp_types import Tool as McpTool

    schema = {"type": "object", "properties": {}}
    mcp = Mcp({"a": stdio(exposure="direct"), "a__b": stdio(exposure="direct")}, tmp_path)
    listed = {
        "a": [McpTool(name="b__c", input_schema=schema)],
        "a__b": [McpTool(name="c", input_schema=schema)],
    }
    for name, tools in listed.items():

        async def fixed(tools=tools):
            return tools

        mcp.connections[name].tools = fixed
    found, problems = await mcp.direct_tools()
    assert [(t.server, t.tool.name) for t in found] == [("a", "b__c")]
    assert "a__b/c is not listed directly" in problems[0]


async def test_a_server_that_fails_to_list_its_tools_does_not_stop_the_others(tmp_path):
    class Broken:
        async def list_tools(self, cursor=None):
            raise RuntimeError("tools/list went wrong")

    mcp = Mcp({"bad": stdio(), "test": stdio()}, tmp_path)

    async def broken_client():
        return Broken()

    mcp.connections["bad"].client = broken_client
    try:
        result = await run(mcp, action="search", query="weather")
        assert "  weather:" in result.text
        assert "bad could not list its tools: tools/list went wrong" in result.text
        found, problems = await mcp.direct_tools()  # no direct servers: nothing to fail
        assert found == [] and problems == []
    finally:
        await mcp.close()


# --- Files in results ------------------------------------------------------------------------


async def test_an_image_is_saved_in_the_project_and_the_model_gets_its_path(tmp_path):
    mcp = Mcp({"art": stdio()}, tmp_path)
    try:
        result = await run(
            mcp, action="call", server="art", tool="picture", arguments={"title": "a lion"}
        )
    finally:
        await mcp.close()
    assert not result.is_error and result.images == []  # the bytes stay out of the context
    assert result.text.startswith(
        "Here is a lion.\n[Saved image (image/png, 66 bytes) to .sheru/mcp-output/"
    )
    saved = list((tmp_path / ".sheru" / "mcp-output").glob("art-picture-*.png"))
    assert len(saved) == 1 and saved[0].read_bytes().startswith(b"\x89PNG")
    assert str(saved[0].relative_to(tmp_path)) in result.text
    assert (tmp_path / ".sheru" / "mcp-output" / ".gitignore").read_text() == "*\n"


def test_audio_and_binary_files_are_saved_too_and_bad_data_is_left_out(tmp_path):
    import base64

    from mcp_types import AudioContent, BlobResourceContents, CallToolResult, EmbeddedResource
    from sheru_coding.mcp import Saver, _output

    sound = base64.b64encode(b"ID3 not really an mp3").decode()
    blob = BlobResourceContents(uri="file:///report.pdf", mime_type="application/pdf", blob=sound)
    result = CallToolResult(
        content=[
            AudioContent(data=sound, mime_type="audio/mpeg"),
            EmbeddedResource(resource=blob),
            AudioContent(data="not base64!", mime_type="audio/mpeg"),
        ]
    )
    text = _output(result, Saver(tmp_path, "voice", "speak")).text
    folder = tmp_path / ".sheru" / "mcp-output"
    assert sorted(p.suffix for p in folder.glob("voice-speak-*")) == [".mp3", ".pdf"]
    assert "[Saved audio (audio/mpeg" in text and "[Saved file (application/pdf" in text
    assert "not valid base64, left out" in text
