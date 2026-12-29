# 1. The loop

> New to language models? [Chapter 0](../00_basics/README.md) explains messages, tokens, the context window and tool calls in a few minutes.

## Problem

Ask a model "how many Python files are here?" and it can tell you which command to run. It cannot run it. You copy the command into a terminal, paste the output back, and wait for the next command. You are the loop.

## Idea

Let the program do the copying and pasting.

![The loop: your prompt goes to the model; if it asks for a tool, your code runs it and appends the result, then asks again; otherwise its text is the answer](images/loop.svg)

The model cannot do anything by itself. It writes a request to use a tool, your code carries it out, and the result goes into the next request.

## Code

**1. Describe the tool.** `BASH` is what the model sees: a name, one sentence, and the arguments it takes. The model never sees the function that does the work.

**2. Do the work.** `bash()` runs the command and returns its output and exit code. The exit code matters, because it tells the model that something failed.

**3. Loop.** This is the whole agent:

```python
while True:
    response = client.chat.completions.create(model=model, messages=messages, tools=[BASH])
    reply = response.choices[0].message
    messages.append(reply.model_dump(exclude_none=True))

    if not reply.tool_calls:
        return reply.content or ""

    for call in reply.tool_calls:
        ...  # run it, then append the result to messages
```

Two details are easy to miss:

- **The model has no memory.** Every request sends the whole conversation again. `messages` is the agent's entire state.
- **Every call needs an answer.** Each result carries the `tool_call_id` it belongs to. If one is missing, many servers reject the next request. That is why even invalid arguments produce a result.

## Try it

Start a model server first ([setup](../README.md#setup)). Then:

```bash
uv run chapters/01_loop/agent.py
```

1. `Create hello.py that prints the first 10 squares, then run it.` Look for the commands it runs before answering.
2. `Run the command "false" and tell me what happened.` Look for the exit code in its reply.
3. `What did I ask you first?` It can tell you, because the whole conversation is sent each time.

## Token cost

79 tokens per request: 20 for the system prompt and 59 for the tool. Measured with `scripts/chapter_tokens.py`.

## Exercises

1. Print `len(messages)` before each request. How does it grow?
2. Remove the exit code from the output and repeat prompt 2.
3. Stop the loop after 10 requests. What should it return?

## Where this lives in production

[`sheru_agent/loop.py`](../../packages/sheru-agent/src/sheru_agent/loop.py), in `_loop` and `_run_tools`. It has the same shape, and adds a turn limit, parallel calls, cancellation that leaves the conversation valid, and refusal to run calls from a reply that was cut off. When a cut-off reply has no calls at all, it asks the model for its next step, up to twice in a row, instead of ending the run.

Next: [Four tools](../02_tools/README.md)
