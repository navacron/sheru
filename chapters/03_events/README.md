# 3. Streaming and events

## Problem

A local model can take a minute to answer, and until then the screen shows nothing. Streaming fixes that. But if the loop prints each piece as it arrives, it becomes tied to the terminal. How would you test it, or put it behind a web page?

## Idea

The loop never prints. It reports what happened, and someone else decides what to do about it.

![The loop calls emit with events in order; a terminal printer, a test's list or anything else can listen](images/events.svg)

## Code

**1. Events are small classes:** `Text`, `ToolStarted`, `ToolFinished` and `Finished`. The loop receives one function, `emit`, and calls it with each event.

**2. Tool calls arrive in pieces.** Text can be shown as it comes, but a tool call cannot run until it is complete:

```text
{"id": "call_1", "name": "bash", "arguments": ""}
{"arguments": "{\"comm"}
{"arguments": "and\": \"ls\"}"}
```

`stream_reply` joins the pieces, using `index` to keep parallel calls apart.

**3. Check that it finished.** If the connection drops, the stream may simply end. Without the `finished` check, half a reply would look like a whole one.

**4. The printer is ordinary code.** `make_printer` is the only part that decides how things look. It prints with `rich`, a library for styled terminal output, whose markup looks like `[bold]text[/bold]`. It uses `markup=False` because model output is data: a stray `[/bold]` should be shown, not interpreted.

## Try it

Start a model server first ([setup](../README.md#setup)). Then:

```bash
uv run chapters/03_events/agent.py
```

1. `Explain what a hash table is in three sentences.` Text should appear as it is written.
2. `Run "sleep 3 && echo done".` Look at the reported time.
3. `List the files in /usr/bin.` The model gets far more of the output than the short preview you see.

## Token cost

79 tokens per request, the same as chapter 1. Events cost nothing, because the model never sees them.

## Exercises

1. Write a second `emit` that saves every event to a file as JSON.
2. Add an event for the start of each model request, and show "thinking..." until text arrives.
3. Send events to two listeners at once without changing the loop.

## Where this lives in production

[`sheru_agent/events.py`](../../packages/sheru-agent/src/sheru_agent/events.py) defines the full set, and [`openai_compat.py`](../../packages/sheru-ai/src/sheru_ai/openai_compat.py) joins the pieces, including for servers that number their calls incorrectly. The production terminal is [`sheru_cli/render.py`](../../packages/sheru-cli/src/sheru_cli/render.py).

Next: [Providers and local models](../04_providers/README.md)
