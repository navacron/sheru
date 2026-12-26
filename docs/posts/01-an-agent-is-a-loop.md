---
title: "An agent is a loop: building a coding agent in 65 lines"
description: "What a coding agent actually is, built from scratch against a local model: one tool, one while loop, then four tools and a Pydantic class."
status: draft, not published
series: Building Sheru, part 1
sources:
  - chapters/01_loop (code, session below run on qwen-local, 2026-12-26)
  - chapters/02_tools
  - scripts/chapter_tokens.py (token counts)
---

<!-- Draft for navacron.com. Every number and code block here comes from the repo: see `sources` above and docs/outreach.md. Before publishing: the repo must be public for the links to work, and the images need copying to the blog. -->

# An agent is a loop

Coding agents look like magic from the outside. You type "fix the failing test", and a few minutes later the test passes. It is easy to assume there is something elaborate inside.

There is not, at least not at the core. A coding agent is a model, a few tools, and a `while` loop. Everything else, the context management, the permissions, the subagents, is built around that loop. This post builds the loop from nothing, against a model running on your own machine, in about 65 lines of Python.

It is the first lesson of [Sheru](https://github.com/navacron/sheru), an open-source coding agent written to be read. Each chapter adds one idea, until you could have written Sheru yourself.

## You are the loop

Ask a chat model "how many Python files are in this folder?" and it will tell you which command to run. It cannot run it. So you copy the command into a terminal, paste the output back, and wait for the next command.

That copying and pasting *is* the agent. The only step is to let a program do it.

![The loop: your prompt goes to the model; if it asks for a tool, your code runs it and appends the result, then asks again; otherwise its text is the answer](../../chapters/01_loop/images/loop.svg)

The model never does anything itself. It writes a request to use a tool: a name and some arguments, in a structured format the API calls a *tool call*. Your code carries it out, and the result goes into the next request.

## The tool

A tool has two halves. One is the description the model sees: a name, a sentence, and the arguments it takes, in JSON Schema:

```python
BASH = {
    "type": "function",
    "function": {
        "name": "bash",
        "description": "Run a shell command and return its output.",
        "parameters": {
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"],
        },
    },
}
```

The other half is the function that does the work. The model never sees it:

```python
def bash(command: str, cwd: str) -> str:
    """What the tool actually does."""
    print(f"$ {command}")
    try:
        done = subprocess.run(
            command, shell=True, cwd=cwd, capture_output=True, text=True, timeout=120
        )
    except subprocess.TimeoutExpired:
        return "Error: the command took longer than 120 seconds"
    output = done.stdout + done.stderr
    return f"{output[-10_000:]}\n(exit code {done.returncode})"
```

Two choices in there matter more than they look. The output ends with the exit code, because that is how the model learns a command failed. And the output is cut to its last 10,000 characters, because a model's context is finite and the end of a command's output is where the errors are.

## The loop

This is the whole agent:

```python
def agent_loop(client: OpenAI, model: str, messages: list, cwd: str) -> str:
    """Ask the model, run what it asks for, and repeat until it stops asking."""
    while True:
        response = client.chat.completions.create(model=model, messages=messages, tools=[BASH])
        reply = response.choices[0].message
        messages.append(reply.model_dump(exclude_none=True))

        if not reply.tool_calls:
            return reply.content or ""

        for call in reply.tool_calls:
            try:
                output = bash(json.loads(call.function.arguments)["command"], cwd)
            except (ValueError, KeyError, TypeError) as error:
                output = f"Error: invalid arguments: {error}"
            messages.append({"role": "tool", "tool_call_id": call.id, "content": output})
```

Ask. If the reply asks for tools, run them, add the results, and ask again. If it does not, its text is the answer.

Two details are easy to miss:

- **The model has no memory.** Every request sends the whole conversation again. The `messages` list is the agent's entire state. That is why context size becomes the central problem of long tasks, and why later chapters spend so much effort on it.
- **Every tool call needs an answer.** Each result carries the `tool_call_id` it answers. If one is missing, many servers reject the next request. So even arguments that cannot be parsed produce a result: an error message the model can read and correct.

## Running it on a local model

The code uses the `openai` library, but no OpenAI account. Ollama, LM Studio, llama.cpp and `mlx_lm.server` all speak the same API, so the agent works with any of them by pointing `base_url` at your server. Here is a real session, with Qwen on a local server:

```text
you> Create hello.py that prints the first 10 squares, then run it.
$ cat > hello.py << 'EOF'
for i in range(1, 11):
    print(i * i)
EOF
python3 hello.py
Created `hello.py` and ran it. Output — the first 10 squares: 1 4 9 16 25 36 49 64 81 100

you> Run the command "false" and tell me what happened.
$ false; echo "exit code: $?"
I ran `false`. ... it produces no output and simply exits with status code 1 (failure).
```

(The answers are shortened. The commands are exactly what the model ran.)

It works. But look at how it wrote the file: a shell here-document, `cat > hello.py << 'EOF'`. With only `bash`, every file edit goes through the shell. Quoting goes wrong, and changing one line of a long file means rewriting all of it.

## Four tools, and a class for each

The fix is a few tools that match the work: `read`, `write`, `edit`, and `bash`. The loop does not change at all. Only the lookup from a tool's name to its function is new.

Writing JSON Schema by hand for each one gets tedious, so the second chapter uses [Pydantic](https://docs.pydantic.dev/), a library for checking that data has the shape you expect. You describe the arguments as a class:

```python
class Edit(BaseModel):
    """Replace text in a file. `old` must match exactly one place."""

    path: str
    old: str = Field(min_length=1)
    new: str
```

One class then does two jobs. `Edit.model_json_schema()` produces the schema the model sees, with the docstring as its description. And `Edit.model_validate_json(text)` checks what the model sent. When the model gets it wrong, the error is precise enough to send straight back:

```text
2 validation errors for Edit
old
  String should have at least 1 character
new
  Field required
```

That is the third idea of the first two chapters: **errors are results**. A missing file or a bad argument does not crash the agent. It becomes text beginning with `Error:`, the model reads it, and tries something else. A good error message says what to do next. `edit` refuses to change text that appears twice, and says "matches 2 places", so the model sends more surrounding text. `read` returns 500 lines and ends with "Continue with offset=501", so the model knows there is more.

## What it costs

Every tool's description is sent with every request, so tools are not free. Measured with one fixed tokenizer:

| | System prompt | Tools | Per request |
|---|---|---|---|
| Chapter 1: `bash` | 20 | 59 | 79 tokens |
| Chapter 2: four tools | 21 | 318 | 339 tokens |

That is why it is four tools and not twenty: `bash` can already search, list and run tests. For comparison, Sheru itself, with its production prompt and tools, sends about 509 tokens before your request.

## From here

The loop is the core, and it stays the same shape all the way to the real agent. What the later chapters add is everything a long task needs around it: streaming, permissions before risky commands, typed messages that can be saved and resumed, surviving the quirks of each local server, and measuring whether any of it helps.

- Read and run [chapter 1](https://github.com/navacron/sheru/tree/main/chapters/01_loop) and [chapter 2](https://github.com/navacron/sheru/tree/main/chapters/02_tools). Each is one file, with offline tests.
- [The chapters index](https://github.com/navacron/sheru/tree/main/chapters) has the setup for Ollama, LM Studio and others.

A safety note, because it matters: the agent in this post runs whatever commands the model writes, without asking. It starts in an empty temporary folder, but nothing confines it there. Chapter 5 adds permissions.

The chapters build on two projects that did this well first: [learn-claude-code](https://github.com/shareAI-lab/learn-claude-code), whose lessons inspired the format, and [Pi](https://github.com/earendil-works/pi), the agent Sheru is measured against.

*Next in the series: what local model servers actually send when they stream, and the habits an agent has to survive.*
