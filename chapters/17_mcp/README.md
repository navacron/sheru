# 17. MCP

## Problem

Every tool so far was written in `agent.py`. But many useful tools already exist as programs of their own: a server that searches your company's documentation, one that runs database queries, one that makes images. **MCP**, the Model Context Protocol, is a common way for such a program to offer its tools. An agent that speaks it can use any of them without new code.

The obvious way to add them is to declare each server's tools next to `read` and `bash`. That works for three tools. A real server can offer a hundred, and every tool description is sent with every request, used or not. Measured below, declaring a 103-tool server costs about 6,300 tokens a request, almost twenty times what this agent's own prompt and tools cost. With a 32,000-token window, that is a fifth of it gone before you type anything. A small model also chooses worse from a hundred tools than from six.

## Idea

Give the agent one tool, `mcp`, that stands in for all of them. It has three actions:

| Action | Returns |
|---|---|
| `search` | Up to 10 tools whose name or description matches some words, grouped by server |
| `describe` | One tool's description and its arguments, as a JSON Schema |
| `call` | The tool's result |

The system prompt gets one line per server, saying what it is for, so the model knows when to search. Those lines come from the configuration file alone, not from the servers. So the request is the same size whether a server offers 5 tools or 100, and whether or not it has started yet.

![The agent's request carries its core tools and one mcp tool, plus one prompt line per server. The mcp tool's three actions reach the servers listed in mcp.json: search finds tools by words, describe returns one tool's arguments, call runs it. A server with 5 tools and a server with 100 tools cost the agent's requests the same.](images/mcp.svg)

This has a price. Using a tool takes two or three steps instead of one: the model searches, perhaps describes, then calls. And the vendor no longer checks the arguments, since the model only sees the `mcp` tool's own schema. The agent checks them instead, and when they are wrong it sends the tool's schema back with the error, so the model can try again.

The servers are listed in `mcp.json`, in the format other agents use, so an entry can be copied from a server's own instructions:

```json
{
  "mcpServers": {
    "demo": {
      "command": "uv",
      "args": ["run", "server.py"],
      "description": "Weather forecasts, sums and word counts"
    },
    "docs": { "url": "https://example.com/mcp", "description": "The product documentation" }
  }
}
```

A `command` is a program the agent starts, which talks MCP over its standard input and output. A `url` is a server that is already running somewhere, reached over HTTP.

Three rules come with programs you did not write:

1. **Off unless you ask.** `--mcp` turns it on. Without it, nothing is added: a small local model keeps its short prompt.
2. **Calling asks you.** `search` and `describe` only read a server's list of tools, so they run freely. `call` may do anything, so chapter 5's permissions ask first. A server may describe its tool as harmless; that grants nothing.
3. **What comes back is not from you.** A tool's description and its results are text written by someone else, like a web page. The prompt line says so.

## Code

This chapter starts from chapter 16's `agent.py`, and uses the official `mcp` package to talk to servers.

**1. The tool's arguments.** One model for all three actions. Each field's description says which action it is for:

```python
class UseMcp(BaseModel):
    """Use a tool of an MCP server listed in the system prompt. First search for a tool, then
    describe it to see its arguments, then call it."""

    action: Literal["search", "describe", "call"]
    server: str = Field("", description="Optional for search")
    tool: str = ""
    query: str = Field("", description="For search: words for what the tool does")
    arguments: dict[str, Any] = Field({}, description="For call, as describe shows")
```

**2. A connection.** The library's `Client` takes either a URL or the command to start. Used with `async with`, it starts the program, agrees on the protocol, and stops the program when the block ends:

```python
    def connect(self, name: str) -> Client:
        server = self.servers[name]
        if server.url is not None:
            return Client(server.url, read_timeout_seconds=MCP_SECONDS)
        assert server.command is not None, f"{name} needs a command or a url"
        params = StdioServerParameters(
            command=server.command, args=server.args, env=server.env or None
        )
        return Client(params, read_timeout_seconds=MCP_SECONDS)
```

Each server's list of tools is asked for once, the first time it is needed, and kept:

```python
    async def tools(self, name: str) -> list:
        if name not in self.listed:
            async with self.connect(name) as client:
                self.listed[name] = (await client.list_tools()).tools
        return self.listed[name]
```

This chapter connects again for each call, which keeps the code short: there is nothing to keep open or to close at the end. Starting a small server takes about half a second. Production keeps each connection open instead; see below.

**3. Search.** Count the query's words in each tool's name and description, and list the best ones under their server's name. The grouping matters more than it looks. An early version printed `demo weather: …` on each line, and a local model sent `"tool": "demo weather"`, copying the whole line.

**4. Describe and call.** The schema the server gave goes back to the model as it is. Before a call, the arguments are checked against it with `jsonschema`, and a mistake returns the schema too:

```python
        schema = json.dumps(tool.input_schema)
        if args.action == "describe":
            return f"{tool.description}\nArguments (JSON Schema): {schema}"
        # The vendor only knows the mcp tool's own schema, so these arguments are checked here.
        validator = Draft202012Validator(tool.input_schema)
        problems = [error.message for error in validator.iter_errors(args.arguments)]
        if problems:
            listed = "; ".join(problems)
            return f"Error: invalid arguments: {listed}\nArguments (JSON Schema): {schema}"
        try:
            async with self.connect(args.server) as client:
                result = await client.call_tool(tool.name, args.arguments)
        except Exception as error:
            return f"Error: {args.server} {tool.name} failed: {reason(error)}"
```

A server that will not start, crashes or times out becomes an error for that call only. The other servers keep working, and so does the agent.

**5. Permissions.** One more case in chapter 5's `needs_asking`:

```python
    if isinstance(args, UseMcp):
        # New: finding a tool only reads the server's list. Running one may do anything, and
        # what the server says about its own tool grants nothing.
        if args.action != "call":
            return None
        return f"it runs {args.tool} on the {args.server} MCP server"
```

Subagents do not get the `mcp` tool: chapter 16's `EXPLORE_TOOLS` and `WORKER_TOOLS` do not name it, and `ChildRules` refuses tools a child was not given.

**6. One more tool.** As with the advisor and `task`, two lines, however many tools the servers have. `main` adds it only with `--mcp`:

```python
def add_mcp(mcp: Mcp) -> None:
    REGISTRY["mcp"] = (UseMcp, mcp.run)
    TOOLS.append(describe("mcp", UseMcp))
```

## Try it

Start a model server first ([setup](../README.md#setup)). `server.py`, next to this chapter, is a small MCP server with a weather tool, a sum, a word count, and with `--tools 100`, a hundred dull tools to search through. Write an `mcp.json` that starts it, in a scratch folder, so your own `~/.config/sheru/mcp.json` is left alone:

```bash
REPO=$PWD                       # run this line in the repository
mkdir -p /tmp/sheru-17 && cd /tmp/sheru-17
cat > mcp.json <<EOF
{"mcpServers": {"demo": {
  "command": "uv",
  "args": ["run", "--project", "$REPO", "$REPO/chapters/17_mcp/server.py", "--tools", "100"],
  "description": "Weather forecasts, sums and word counts"}}}
EOF
SHERU_MCP_FILE=$PWD/mcp.json uv run --project "$REPO" "$REPO/chapters/17_mcp/agent.py" --mcp
```

1. Ask `What is the weather in Oslo today?` Watch the `[mcp]` lines: a search, perhaps a describe, then the call, which asks you first. Answer `y`.
2. Type `/context`. The `Tool definitions` line is the same as without the hundred extra tools. Quit, remove `"--tools", "100"` from `mcp.json`, start again, and check.
3. Ask `Add 1234 and 4321 with the MCP tools.` If the model guesses the arguments wrong, the error shows it the schema. Does it get it right on the second try?
4. Start without `--mcp` and ask about the weather again. The model has no `mcp` tool, and should say it cannot look it up.

Any MCP server works the same way. For a remote one that needs no sign-in, give its `url` instead of a `command`.

## Token cost

Measured with the `o200k_base` tokenizer:

| What | Tokens |
|---|---|
| Every request in chapter 16, without `task` or the advisor | 339 |
| The `mcp` tool's description, added to every request | 186 |
| The prompt lines: a header, and one line per server | 44 for one server |
| Declaring the demo server's 3 tools directly instead | 180 |
| Declaring the same server with `--tools 100`, 103 tools, directly | 6,280 |

For a server with three tools, declaring them is cheaper than the `mcp` tool. The trade turns early: at about 60 tokens a tool, four tools already cost more than `mcp` and its prompt line, 230 tokens, and a hundred cost twenty-seven times as much, on every request. The `mcp` way also pays a step or two each time a tool is used, which declaring avoids.

One live run with a local Qwen model, against the 103-tool server: it searched for "weather forecast", called `weather` with `{"city": "Oslo"}`, and answered, in three requests and 2,751 input tokens altogether.

## Exercises

1. Let a server be marked `"exposure": "direct"` in `mcp.json`, and declare its tools as ordinary tools, named `server__tool`, at startup. Which of your servers would you mark? What goes wrong if two servers' tools end up with the same name?
2. Load a project's own `.sheru/mcp.json` too. An entry is a command that would run on your machine as soon as the model uses it, so load it only after the user trusts the folder: add the file to chapter 14's `fingerprint`, so that changing it asks again.
3. Keep each server's connection open between calls. The library's connections must be closed by the same asyncio task that opened them, and this agent runs each message in a task of its own. Hint: give each connection a task of its own that opens it, hands it over, and waits for a signal to close it.

## Where this lives in production

[`sheru_coding/mcp.py`](../../packages/sheru-coding/src/sheru_coding/mcp.py) has the same `mcp` tool with the same three actions, and the same rules: off by default, calls ask, results are untrusted. Turn it on with `sheru --mcp`, `mcp = true` in `~/.config/sheru/config.toml`, or `/mcp on` in a chat. `sheru mcp list` starts each server and counts its tools.

Production adds what the exercises suggest. `"exposure": "direct"` declares a server's tools by name, and permissions for them are keyed by server and tool, never by the joined name, which two different pairs can share. A project's `.sheru/mcp.json` loads only in a trusted folder, it cannot `allow` its own tools, and it cannot replace a server of yours. Each connection is held open by a task of its own, and restarted after a crash or a timeout. A server's error output goes to a log file in `~/.local/share/sheru/mcp-logs/` rather than over your chat. And this chapter keeps only a result's text; production saves the images, audio and other files a tool returns into `.sheru/mcp-output/`, and gives the model their paths. A generated image costs the conversation one line, and the model `read`s it only if it wants to look.

It also signs in. A remote server that wants an API key gets it in `headers`, written as `${NAME}` so the key stays in your environment, not in the file. One that uses OAuth, such as OpenRouter's, is signed in to with `sheru mcp login NAME`, which opens your browser. The tokens are kept on your machine and refreshed as needed.

Chapter 18, on ablations, is not written yet. Every choice from chapter 11 on was a guess about what helps; it will turn each one off, run the same tasks with chapter 10's bench, and see. Until then, Sheru's own studies are in [`evals/ablations`](../../evals/ablations/README.md).
