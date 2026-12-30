# 7. Streaming from real servers

## Problem

[Chapter 3](../03_events/README.md) streamed replies from a well-behaved server. Run an agent against several local servers, and the stream turns out to differ from one to the next:

- One numbers every tool call `0`, so two calls get glued into one, with broken JSON.
- One sends tool calls without an `id`, and the next request fails because the result answers nothing.
- One says `finish_reason: "stop"` after sending tool calls, so an agent that trusts it stops working.
- A model that thinks before answering sends its reasoning in a field OpenAI's format does not have. An agent that ignores it shows nothing for a minute.
- When a reply hits the output limit, the last tool call is cut off part way, and its arguments are incomplete.
- A dropped connection simply ends the stream, and half a reply looks like a whole one.
- Token counts are missing unless you ask for them.

Each is small. Together they decide whether an agent works on your machine.

## Idea

Put everything about the stream in one class. `Reply` takes chunks as they arrive, shows text and thinking at once, and at the end produces one finished `Assistant` message, or an error. The rest of the program only ever sees finished messages, so none of it needs to know about chunks.

![Chunks from the server go into Reply, which shows text and thinking as they arrive and joins tool-call pieces; finish checks the reply ended properly and returns one Assistant message](images/streaming.svg)

This chapter builds on [chapter 6](../06_types/README.md): the same tools, hooks, typed messages and saved conversation. `from_openai` is replaced by `Reply`, and `Assistant` gains four fields.

## What a stream looks like

With `stream=True`, the server sends many small chunks instead of one reply. The `openai` library turns each into a Pydantic object. Here are the parts that matter, with everything else removed:

```text
{"choices": [{"delta": {"reasoning_content": "The user wants"}}]}
{"choices": [{"delta": {"content": "I'll look."}}]}
{"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "call_1", "function": {"name": "read", "arguments": ""}}]}}]}
{"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": "{\"path\": \"a."}}]}}]}
{"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": "txt\"}"}}]}}]}
{"choices": [{"delta": {}, "finish_reason": "tool_calls"}]}
{"choices": [], "usage": {"prompt_tokens": 1200, "completion_tokens": 30, "prompt_tokens_details": {"cached_tokens": 1000}}}
```

- **`delta`** holds what is new in this chunk: some text, some thinking, or a piece of a tool call.
- **A tool call's first piece** has its `index`, `id` and `name`. Later pieces have only the `index` and more `arguments` text. The arguments are valid JSON only when joined.
- **`finish_reason`** comes once, at the end: `stop`, `tool_calls`, or `length` if the output limit was reached.
- **`usage`** comes last, in a chunk with no `choices`, and only if the request had `stream_options={"include_usage": True}`.

## Code

**1. `Assistant` gains four fields:** `thinking`, `stop`, and `usage`, a small Pydantic class with three counts. `usage: Usage = Usage()` is a safe default, as lists are, because Pydantic copies it for each message.

**2. `Reply.add` handles one chunk.** Text and thinking are added to what came before and passed to `show` at once. Tool-call pieces go to `add_call`.

**3. Thinking is in the extra fields.** OpenAI's format has no field for reasoning, so servers made up their own. The two common names are `reasoning_content` and `reasoning`, and some servers have changed from one to the other between versions. The library keeps fields it does not know in `model_extra`, a Pydantic feature: a dictionary of extra fields that a class allows. `Reply` looks for both names.

**4. `add_call` joins the pieces.** It finds the call with the same `index` and adds the new text to its arguments. If a piece arrives with a different `id` but the same `index`, it starts a new call, for servers that number every call `0`.

**5. `finish` checks the end.** No `finish_reason` means the stream stopped early: it raises an error instead of returning half a reply. A call with no `id` gets one made up. If there are tool calls, `stop` is `tool_calls`, whatever the server said.

**6. The loop refuses cut-off calls.** If `stop` is `length`, the arguments of the last call may be incomplete. Running `write` with half the file would be worse than not running it. Each call gets a result saying so, and the model can try again in smaller pieces. Every call still gets a result, because servers reject a conversation with an unanswered call.

**7. Invalid JSON is the model's problem, not a crash.** `run_tool` already checks arguments with `model_validate_json`, which reports bad JSON as a validation error. The model sees `Error: invalid arguments` and sends the call again.

**8. Thinking is sent back.** Chat templates such as Qwen's show the model its own reasoning since your last message. Leave it out and the model sees turns with no thinking, copies them and stops planning. In Sheru's tier 1b runs that meant thinking on 9% of turns instead of 72%, twice the turns, and far more tokens ([proposal 06](../../docs/proposals/06-send-thinking-back.md)). OpenAI's format has no field for it, so `to_openai` uses `reasoning_content`, the one local servers read. The full harness sends it back in whichever field it came in.

| What the server does | What goes wrong without care | Where it is handled |
|---|---|---|
| Numbers every call 0 | Calls glued together | `add_call`: a new `id` starts a new call |
| Sends no `id` | Next request rejected | `finish`: makes one up |
| Says `stop` after tool calls | Agent stops early | `finish`: calls mean `tool_calls` |
| Sends thinking in an extra field | Nothing shown for a minute | `add`: reads `model_extra` |
| Hits the output limit | Half-written file | loop: `CUT_OFF` instead of running |
| Drops the connection | Half a reply treated as whole | `finish`: no `finish_reason` is an error |
| Sends no counts | No idea how full the context is | `stream_options` in `ask` |

## Try it

Start a model server first ([setup](../README.md#setup)). This agent works in the folder you start it from:

```bash
REPO=$PWD                       # run this line in the repository
mkdir -p /tmp/sheru-7 && cd /tmp/sheru-7
uv run --project "$REPO" "$REPO/chapters/07_streaming/agent.py"
```

1. `Explain recursion in two sentences.` With a model that thinks, such as Qwen 3, its reasoning appears dimmed before the answer. After each answer, a line shows the tokens sent, how many came from the server's cache, and the tokens received.
2. Ask a second question and compare the counts. The cached part grows, because each request starts with the one before it. [Chapter 11](../11_context_budget/README.md) explains the cache, and how to keep it.
3. `Read every file here and summarize them.` with two or three files present. Watch for two tool calls from one reply.

## Token cost

339 tokens per request, the same as chapters 2, 5 and 6. Streaming changes how the reply arrives, not what is sent.

## Exercises

1. Add `max_tokens=60` to the request in `ask`, and ask for a long file to be written. Watch the cut-off call get refused, and see what the model does next.
2. Some servers put thinking inside the text, between `<think>` and `</think>`. Make `Reply` split it out. The tags can arrive split across chunks, such as `<thi` and `nk>`. How do you handle that?
3. Make `finish` raise an error for a call with no `name`. Which server behavior would cause one?

## Where this lives in production

[`sheru_ai/openai_compat.py`](../../packages/sheru-ai/src/sheru_ai/openai_compat.py) has `_Reply` and `_PartialCall`, the same design. It adds:

- **Arguments become a dictionary** in the adapter, and bad JSON is recorded in `ToolCall.parse_error` for the loop to report.
- **Stream events:** instead of calling `show`, the provider yields `TextDelta` and `ThinkingDelta`, then exactly one `MessageDone`. The rule "deltas, then one finished message" is in the `Provider` protocol in [`types.py`](../../packages/sheru-ai/src/sheru_ai/types.py), so every provider behaves the same way.
- **Errors by kind:** a dropped stream raises `TransientError`, which can be retried, and a context that is too long raises `ContextOverflowError`, which a hook can fix. They are in [`errors.py`](../../packages/sheru-ai/src/sheru_ai/errors.py).
- **Usage without overlap:** `Usage` counts uncached, cached and newly cached input separately, so prices can be applied. `ModelProfile.cost` prices them.
- **`content_filter`** becomes a `refusal`.

[`anthropic_provider.py`](../../packages/sheru-ai/src/sheru_ai/anthropic_provider.py) does the same job for a stream of a different shape: blocks that start, grow and stop, with thinking as a block of its own.

The loop's check for cut-off calls is `_why_not` in [`sheru_agent/loop.py`](../../packages/sheru-agent/src/sheru_agent/loop.py).

Next: [Async](../08_async/README.md)
