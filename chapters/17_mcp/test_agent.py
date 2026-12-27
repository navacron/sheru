"""Chapter 17's tests: the `mcp` tool against the real server in server.py, started over stdio,
and a scripted model. No model server needed."""

import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace

from openai.types.chat import ChatCompletionChunk

SERVER = Path(__file__).with_name("server.py")


def server(agent, *extra, description="Weather and sums"):
    return agent.McpServer(
        command=sys.executable, args=[str(SERVER), *extra], description=description
    )


def use(agent, servers, **args):
    mcp = agent.Mcp(servers)
    return mcp, asyncio.run(mcp.run(agent.UseMcp(**args), Path(".")))


def chunk(content=None, finish=None, tool=None):
    delta = {"content": content} if content else {}
    if tool:
        delta["tool_calls"] = [{"index": 0, "id": "c1", "type": "function", "function": tool}]
    data = {"id": "x", "object": "chat.completion.chunk", "created": 0, "model": "m"}
    data["choices"] = [{"index": 0, "delta": delta, "finish_reason": finish}]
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


class Model:
    """Plays back replies: a string, or a dict for one tool call."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **request):
        self.requests.append(json.loads(json.dumps(request)))
        reply = self.replies.pop(0)
        if isinstance(reply, dict):
            return Stream([chunk(tool=reply, finish="tool_calls")])
        return Stream([chunk(reply), chunk(finish="stop")])


def mcp_call(**arguments):
    return {"name": "mcp", "arguments": json.dumps(arguments)}


def test_the_request_is_the_same_size_with_5_or_100_tools(agent):
    """The point of the chapter: one tool stands in for all of them."""
    sizes = []
    for extra in ((), ("--tools", "100")):
        mcp, found = use(agent, {"tools": server(agent, *extra)}, action="search", query="filler")
        assert ("filler_" in found) == bool(extra)  # the server really has them
        system = agent.system_prompt([], mcp=mcp)
        sizes.append(len(system) + len(json.dumps(agent.TOOLS)))
    assert sizes[0] == sizes[1]


def test_search_describe_and_call(agent):
    servers = {"demo": server(agent)}
    _, found = use(agent, servers, action="search", query="weather forecast")
    assert found.splitlines()[:2] == [
        'server "demo":',
        "  weather: Today's weather forecast for a city.",
    ]
    _, described = use(agent, servers, action="describe", server="demo", tool="add")
    assert "Add two whole numbers." in described and '"required": ["a", "b"]' in described
    _, called = use(
        agent, servers, action="call", server="demo", tool="add", arguments={"a": 2, "b": 3}
    )
    assert called == "5"


def test_bad_arguments_come_back_with_the_schema(agent):
    _, result = use(
        agent,
        {"demo": server(agent)},
        action="call",
        server="demo",
        tool="add",
        arguments={"a": "x"},
    )
    assert result.startswith("Error: invalid arguments:")
    assert "'b' is a required property" in result and '"properties"' in result


def test_a_server_that_does_not_start_leaves_the_others_working(agent):
    broken = agent.McpServer(command=sys.executable, args=["-c", "raise SystemExit(1)"])
    servers = {"broken": broken, "demo": server(agent)}
    _, found = use(agent, servers, action="search", query="weather")
    assert "  weather:" in found and "broken did not start" in found
    _, called = use(agent, servers, action="call", server="broken", tool="x")
    assert called.startswith("Error: broken did not start")
    _, unknown = use(agent, servers, action="call", server="nope", tool="x")
    assert unknown == "Error: there is no MCP server 'nope'. There are: broken, demo"


def test_finding_a_tool_asks_nothing_and_calling_one_asks(agent, tmp_path):
    asked = []
    permissions = agent.Permissions(tmp_path, ask=lambda question: asked.append(question) or "n")
    search = agent.UseMcp(action="search", query="weather")
    call = agent.UseMcp(action="call", server="demo", tool="weather", arguments={"city": "Oslo"})
    assert asyncio.run(permissions.before_tool("mcp", search)) is None and not asked
    assert asyncio.run(permissions.before_tool("mcp", call)) == "The user said no"
    assert "it runs weather on the demo MCP server" in asked[0]


def test_the_agent_searches_then_calls(agent, tmp_path):
    mcp = agent.Mcp({"demo": server(agent, description="Weather and sums")})
    agent.add_mcp(mcp)
    model = Model(
        mcp_call(action="search", query="weather"),
        mcp_call(action="call", server="demo", tool="weather", arguments={"city": "Oslo"}),
        "Sunny in Oslo.",
    )
    system = agent.system_prompt([], mcp=mcp)
    messages = [agent.User(text="weather in Oslo?")]
    profile = agent.Profile(model="m")
    asyncio.run(agent.agent_loop(model, profile, messages, tmp_path, [], system=system))
    results = [m.text for m in messages if isinstance(m, agent.ToolResult)]
    assert results[1] == "Sunny in Oslo, 21 degrees, light wind from the west."
    assert "- demo: Weather and sums" in model.requests[0]["messages"][0]["content"]
    assert [t["function"]["name"] for t in model.requests[0]["tools"]].count("mcp") == 1


def test_mcp_json_entries_from_other_tools_load(agent, tmp_path):
    path = tmp_path / "mcp.json"
    entry = {"type": "stdio", "command": "uvx", "args": ["x"], "disabled": False}
    path.write_text(json.dumps({"mcpServers": {"x": entry, "web": {"url": "https://e.com/mcp"}}}))
    servers = agent.load_servers(path)
    assert servers["x"].command == "uvx" and servers["web"].url == "https://e.com/mcp"
    assert agent.load_servers(tmp_path / "none.json") == {}
