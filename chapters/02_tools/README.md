# 2. Four tools

## Problem

With only `bash`, the model edits files with commands like `sed` and `cat <<EOF`. Quoting goes wrong, and rewriting a long file to change one line is slow and wasteful.

## Idea

Give it a few tools that match the work: `read`, `write`, `edit` and `bash`. The loop does not change. Only the lookup from tool name to function is new.

![A tool call is looked up in the registry, its arguments are checked by a Pydantic class, then its function runs. Success and errors both go back as text](images/tools.svg)

Why only four? Every tool's description is sent with every request, and `bash` can already search and list files.

## Code

**1. One class describes the arguments.** Pydantic uses it twice: to produce the schema the model sees, and to check what the model sends.

```python
class Edit(BaseModel):
    """Replace text in a file. `old` must match exactly one place."""

    path: str
    old: str = Field(min_length=1)
    new: str
```

The docstring becomes the tool's description. It is part of the prompt, so write it for the model.

**2. `edit` insists on one match.** If the text appears twice, changing the first might be wrong. Failing with "matches 2 places" lets the model send more surrounding text.

**3. `read` says when it stops early.** It returns 500 lines and ends with a note such as `Continue with offset=501`. A silent cut would leave the model thinking it had seen everything.

**4. Errors are results.** `run_tool` turns every failure into text beginning with `Error:`. A missing file does not crash the agent. The model reads the message and tries something else, so a good error message says what to do next.

## Try it

Start a model server first ([setup](../README.md#setup)). Then:

```bash
uv run chapters/02_tools/agent.py
```

1. `Write a Python file with three small functions, then rename one of them.` Look for `edit` instead of a second `write`.
2. `Read the file nothing.txt.` Look at how it handles the error.
3. `Create a file with 1000 numbered lines using bash, then tell me what line 700 says.` Does it use `offset`, or a command?

## Token cost

339 tokens per request: 21 for the system prompt and 318 for the four tools. That is 260 more than chapter 1.

## Exercises

1. Add a `list_files` tool. How many tokens does it cost, and does the model do better with it?
2. Make the `edit` error include the line numbers of the matches.
3. Remove the note about remaining lines and ask about the end of a long file.

## Where this lives in production

[`sheru_agent/tools.py`](../../packages/sheru-agent/src/sheru_agent/tools.py) has `FunctionTool` and `ToolRegistry`, the same idea as `describe` and `REGISTRY`. The production versions of the four tools are in [`sheru_coding/files.py`](../../packages/sheru-coding/src/sheru_coding/files.py) and [`shell.py`](../../packages/sheru-coding/src/sheru_coding/shell.py). They add safe file replacement, detection of files that changed since they were read, line endings and encodings, and live output.

Next: [Streaming and events](../03_events/README.md)
