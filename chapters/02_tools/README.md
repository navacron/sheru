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

> **New to Pydantic?** It is a library for one job: checking that data has the shape you expect, and turning it into Python objects. You describe the shape as a class, and Pydantic does the rest. Everything below is all this chapter uses.
>
> **A class lists fields with types.** Subclass `BaseModel` and write one line per field: a name, a type, and optionally a default. `offset: int = 1` means "an integer, 1 if missing". A field with no default is required.
>
> **Creating an object checks it.** `Read(path="a.py", offset="10")` gives `Read(path='a.py', offset=10)`: the text `"10"` became the number 10. `Read(path="a.py", offset="ten")` raises a `ValidationError` instead:
>
> ```text
> 1 validation error for Read
> offset
>   Input should be a valid integer, unable to parse string as an integer
> ```
>
> **`Field` adds limits and descriptions.** `Field(min_length=1)` rejects an empty string, and `Field(1, ge=1, description="...")` means "default 1, at least 1", with a note for the model.
>
> **`model_validate_json` checks JSON text.** The model sends arguments as JSON text, such as `{"path": "a.py", "old": ""}`. `Edit.model_validate_json(text)` either returns an `Edit`, or raises a `ValidationError` that lists every problem. `run_tool` sends that list back to the model, so it can fix its call:
>
> ```text
> 2 validation errors for Edit
> old
>   String should have at least 1 character
> new
>   Field required
> ```
>
> **`model_json_schema` describes the class** in JSON Schema, the format tool definitions use. For `Edit`, it gives:
>
> ```json
> {"description": "Replace text in a file. `old` must match exactly one place.",
>  "properties": {"path": {"title": "Path", "type": "string"},
>                 "old": {"minLength": 1, "title": "Old", "type": "string"},
>                 "new": {"title": "New", "type": "string"}},
>  "required": ["path", "old", "new"], "title": "Edit", "type": "object"}
> ```
>
> `describe` removes the `title` entries, which only repeat the names and cost tokens, and moves `description` to where the tool definition expects it.
>
> So one class gives both directions: the schema tells the model what to send, and validation checks what it sent. [Chapter 6](../06_types/README.md) uses Pydantic for messages too, with a few more features.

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
