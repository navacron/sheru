"""A small MCP server for trying chapter 17: weather, sums, a word count, and as many dull
tools as you ask for, to see that the agent's requests stay the same size.

    uv run chapters/17_mcp/server.py                 # over stdio, as mcp.json starts it
    uv run chapters/17_mcp/server.py --tools 100     # with 100 more tools
    uv run chapters/17_mcp/server.py --http 8765     # at http://127.0.0.1:8765/mcp
"""

import sys

from mcp.server.mcpserver import MCPServer

server = MCPServer("chapter-17", log_level="WARNING")  # quiet: stderr shares your terminal


@server.tool()
def weather(city: str) -> str:
    """Today's weather forecast for a city."""
    return f"Sunny in {city}, 21 degrees, light wind from the west."


@server.tool()
def add(a: int, b: int) -> int:
    """Add two whole numbers."""
    return a + b


@server.tool()
def word_count(text: str) -> int:
    """Count the words in a text."""
    return len(text.split())


def filler(number: int):
    def tool(value: str = "") -> str:
        return f"filler {number}: {value}"

    tool.__name__ = f"filler_{number:03d}"
    tool.__doc__ = f"Filler tool number {number}, which does nothing useful."
    return tool


if "--tools" in sys.argv:
    for number in range(int(sys.argv[sys.argv.index("--tools") + 1])):
        server.tool()(filler(number))

if __name__ == "__main__":
    if "--http" in sys.argv:
        port = int(sys.argv[sys.argv.index("--http") + 1])
        server.run("streamable-http", host="127.0.0.1", port=port)
    else:
        server.run()
