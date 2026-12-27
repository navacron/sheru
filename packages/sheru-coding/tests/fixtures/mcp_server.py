"""A small MCP server for the tests: a few real tools, and as many filler tools as asked for.

python mcp_server.py                 # stdio
python mcp_server.py http PORT       # streamable HTTP at http://127.0.0.1:PORT/mcp
SHERU_TEST_TOOLS=100 python mcp_server.py
"""

import asyncio
import os
import sys

from mcp.server.mcpserver import MCPServer

server = MCPServer("sheru-test")


@server.tool()
def add(a: int, b: int) -> int:
    """Add two whole numbers."""
    return a + b


@server.tool()
def echo(text: str) -> str:
    """Return the text unchanged."""
    return text


@server.tool()
def weather(city: str) -> str:
    """Today's weather forecast for a city."""
    return f"Sunny in {city}, 21 degrees."


@server.tool()
async def slow(seconds: float) -> str:
    """Wait, then answer. For timeout tests."""
    await asyncio.sleep(seconds)
    return "finally"


@server.tool()
def crash() -> str:
    """Stop the server process at once. For crash tests."""
    os._exit(3)


@server.tool()
def pid() -> int:
    """The server's process id, so a test can check that it stopped."""
    return os.getpid()


def filler(number: int):
    def tool(value: str = "") -> str:
        return f"filler {number}: {value}"

    tool.__name__ = f"filler_{number:03d}"
    tool.__doc__ = f"Filler tool number {number}, which does nothing useful."
    return tool


for number in range(int(os.environ.get("SHERU_TEST_TOOLS", "0"))):
    server.tool()(filler(number))


if __name__ == "__main__":
    if sys.argv[1:2] == ["http"]:
        server.run("streamable-http", host="127.0.0.1", port=int(sys.argv[2]))
    else:
        server.run()
