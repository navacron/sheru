---
title: "What local model servers actually send"
description: "A coding agent's reply arrives in dozens of small pieces, and every local server sends them a little differently. What a stream really contains, the habits an agent has to survive, and how to measure your own server before trusting it."
status: draft, not published
series: Building Sheru, part 2
sources:
  - the stream below, captured from qwen-local on 2026-12-26
  - chapters/07_streaming (the habits, and Reply)
  - chapters/09_models (check, and its output on qwen-local)
  - scripts/chapter_tokens.py
---

<!-- Draft for navacron.com. Every number and code block here comes from the repo or from the capture named in `sources`: see docs/outreach.md. Before publishing: the repo must be public for the links to work, and the images need copying to the blog. -->

# What local model servers actually send

[Part 1](01-an-agent-is-a-loop.md) built a coding agent as a loop: ask the model, run the tools it asks for, ask again. It waited for each reply to arrive whole.

A real agent cannot wait. A local model can think for a minute before it acts, and a screen that shows nothing for a minute looks broken. So agents *stream*: the server sends the reply in small pieces as it is generated. That is where most of the trouble with local models turns out to live. Not in the model, but in how each server packages what the model says.

## What a stream looks like

Here is a real one. I gave Qwen, on a local server, a `read` tool and asked it to "Read a.txt and b.txt". The server sent 45 chunks. Here are the ones that matter, with empty fields removed:

```text
{"choices": [{"delta": {"reasoning_content": "The"}}]}
{"choices": [{"delta": {"reasoning_content": " user"}}]}
   ... 25 more pieces of thinking ...
{"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "call_ec2a…_0", "function": {"name": "read"}, "type": "function"}]}}]}
{"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": "{"}}]}}]}
{"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": "\"path\":\""}}]}}]}
{"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": "a"}}]}}]}
{"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": ".txt"}}]}}]}
   ... the rest of call 0, then call 1 the same way, with "index": 1 ...
{"choices": [{"delta": {}, "finish_reason": "tool_calls"}]}
{"choices": [], "usage": {"completion_tokens": 77, "prompt_tokens": 169, "completion_tokens_details": {"reasoning_tokens": 27}, "prompt_tokens_details": {"cached_tokens": 0, "prefix_tokens": 128, "lost_state": false}}}
```

Four things to notice:

- **Each chunk holds only what is new**, in `delta`: a few characters of thinking, of text, or of a tool call.
- **A tool call arrives in pieces.** The first piece has an `index`, an `id` and the tool's `name`. Later pieces have only the `index` and a few more characters of `arguments`. The arguments are valid JSON only once every piece is joined: `{"path":"a.txt"}`.
- **The thinking is in `reasoning_content`.** OpenAI's format has no field for a model's reasoning, so servers invented one. This one is `reasoning_content`. Others use `reasoning`.
- **The counts come last**, in a chunk with no `choices`, and only because the request asked for them with `stream_options={"include_usage": True}`. This server also adds fields of its own about its cache: `prefix_tokens` and `lost_state`.

This server is well behaved. Each call has its own index and id, and the stream ends with the right `finish_reason`. Not every server is.

## The habits an agent has to survive

Run an agent against several local servers and their versions, and you meet these:

| What the server does | What goes wrong without care |
|---|---|
| Numbers every tool call `0` | Two calls are glued into one, with broken JSON |
| Sends a call without an `id` | The next request is rejected: the result answers nothing |
| Says `finish_reason: "stop"` after sending tool calls | The agent thinks the model is done, and stops working |
| Puts thinking in a field the client does not know | Nothing appears on screen for a minute |
| Hits the output limit part way through a call | A `write` call with half a file in it |
| Drops the connection | Half a reply looks like a whole one |
| Sends no token counts unless asked | The agent has no idea how full the context is |

Each is small. Together they decide whether an agent works on your machine.

## Collect the stream in one place

The fix that works is to let one class handle every chunk, and let nothing else in the program know chunks exist. In the [chapter on streaming](https://github.com/navacron/sheru/tree/main/chapters/07_streaming), that class is `Reply`. It takes chunks as they arrive, shows text and thinking at once, and at the end hands over one finished message, or raises an error.

![Chunks from the server go into Reply, which shows text and thinking as they arrive and joins tool-call pieces; finish checks the reply ended properly and returns one Assistant message](../../chapters/07_streaming/images/streaming.svg)

Each habit then has one place where it is handled:

- **Joining calls:** a piece is added to the call with the same `index`, unless it brings a *different* `id`. Then it starts a new call, for servers that number everything `0`.
- **Finishing:** no `finish_reason` at all means the stream was cut, and that is an error, not a reply. A call with no `id` gets one made up. If there are tool calls, the reply is treated as asking for tools, whatever the server said.
- **Thinking:** the `openai` library keeps fields it does not know in `model_extra`, a feature of Pydantic, the library it uses for its data. `Reply` looks there for both `reasoning_content` and `reasoning`.
- **Cut-off calls are refused.** If the reply stopped at the output limit, the last call's arguments may be incomplete. Running `write` with half a file would be worse than not running it. The agent answers each call with a message saying so, and the model tries again in smaller pieces.

The rest of the agent then deals only in finished messages. That one boundary is also what makes the quirks testable: each habit in the table has a test that replays the chunks a misbehaving server would send.

## Then measure the server

Streaming is half of it. The other half is that a local model is not a known quantity. A hosted model's context size and output limit are on a web page. A local model's depend on the server, its version and its settings, and the failures are silent:

- **The server keeps less context than the model allows.** When a conversation outgrows it, the start is dropped without an error. The start is usually the system prompt and your request. The agent begins acting strangely, and nothing says why.
- **Tool calls fail some of the time.** A call comes back as plain text, or with a number sent as a string. One failure in five sounds tolerable, until you remember a task takes dozens of calls.

So the [model chapter](https://github.com/navacron/sheru/tree/main/chapters/09_models) writes what you know about the model in a small `model.toml`, and adds a `check` command that measures three things before you trust it:

- **Tool calls:** the same request five times. Five out of five, or the model is not ready for agent work.
- **Context:** a code word, then filler up to 75% of the window, then "what was the code word?" If the answer lacks it, or the server reports far fewer tokens than were sent, the server cut the start.
- **Speed and cache:** the same long prompt twice. Every turn of an agent resends the whole conversation, so a server that caches the start of prompts makes long tasks much faster.

On the server used for this post, it said:

```text
Checking qwen-local, context_window 32,768
  ok   Tool calls: 5 of 5 correct
  ok   Context: 20,551 tokens kept, with the start intact
  ok   Speed and cache: 2.8s, then 0.9s (2,048 tokens reported cached); about 52 output tokens a second
```

If the context check fails on yours, raise the server's context length. For Ollama, that is `OLLAMA_CONTEXT_LENGTH=32768 ollama serve`; its default may be too small for an agent. Then run the check again.

In Sheru itself, this is `sheru doctor`.

## None of this costs tokens

Every tool description is sent with every request, so features usually cost tokens. These do not. The chapters' agent sends the same 339 tokens per request with or without streaming and the profile. They change how the reply arrives and what the request is allowed to ask for, not what is sent.

## Try it

You need [uv](https://docs.astral.sh/uv/) and any local server that speaks OpenAI's API, such as Ollama, LM Studio, llama.cpp or `mlx_lm.server`:

```bash
git clone https://github.com/navacron/sheru && cd sheru
REPO=$PWD
mkdir -p /tmp/sheru-9 && cd /tmp/sheru-9
SHERU_BASE_URL=http://localhost:11434/v1 \
  uv run --project "$REPO" "$REPO/chapters/09_models/agent.py" check
```

Change `SHERU_BASE_URL` to your server's address. LM Studio normally uses port 1234, and `mlx_lm.server` port 8080.

The [streaming chapter](https://github.com/navacron/sheru/tree/main/chapters/07_streaming) has the whole `Reply` class and its tests, and the [model chapter](https://github.com/navacron/sheru/tree/main/chapters/09_models) has the checks.

*Next in the series: how to measure a coding agent honestly, and what Sheru and Pi did on Terminal-Bench.*
