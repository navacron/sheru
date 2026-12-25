# 4. Providers and local models

## Problem

The loop so far is written in OpenAI's format. Many servers use it, but not all. Anthropic's API differs in several ways:

| | OpenAI format | Anthropic format |
|---|---|---|
| System prompt | The first message | A separate field |
| Tool arguments | A JSON string | An object |
| Tool results | One message each | Together, in one user message |
| Reasoning | Varies by server | Signed blocks to send back unchanged |
| Images from a tool | Not allowed in a tool message | Allowed inside a tool result |

Handling both inside the loop would fill it with special cases.

## Idea

Define our own messages. Each vendor gets one adapter that translates in both directions.

```text
loop ── User, Assistant, ToolResult ──┬──▶ openai_provider    ──▶ Ollama, LM Studio, MLX, OpenRouter
                                      └──▶ anthropic_provider ──▶ Anthropic
```

## Code

**1. Our format** is a few small classes. A provider is any function that takes the system prompt, messages and tools, and returns an `Assistant`.

**2. `openai_provider`** turns arguments into JSON strings and back. Small models sometimes write invalid JSON. `parse` then returns `{}`, and the tool replies with an example of what it expected.

**3. `anthropic_provider`** groups all results of a turn into one user message. It also keeps each original reply, because Anthropic signs its reasoning and expects it back unchanged.

**4. The loop** now has no vendor in it:

```python
reply = ask(SYSTEM, messages, TOOLS)
```

This version does not show text as it arrives, to keep the translation easy to see.

**5. Images** show why our own format pays off. Suppose `read` could return a screenshot. In our format that is one more field on the tool result, and the loop does not change. Each adapter decides how to send it:

- **Anthropic** puts the image inside the tool result.
- **OpenAI-style servers** accept images only in user messages. So the adapter sends the tool's text as usual, then adds one user message with the turn's images, each labelled with the file it came from.

Models that cannot see images get the text alone. This chapter's agent stays text only; exercise 4 adds images.

## Try it

Start a model server first ([setup](../README.md#setup)). Then:

```bash
uv run chapters/04_providers/agent.py
```

To compare with Anthropic, which costs money, set up credentials for its API and run:

```bash
SHERU_PROVIDER=anthropic SHERU_MODEL=claude-haiku-5-5 uv run chapters/04_providers/agent.py
```

1. `Create three files named a, b and c.` Does the model make several calls at once, or one per turn?
2. `Write a file containing a single double quote character.` This is a good test of JSON escaping.
3. Ask two models the same thing and compare the token counts.

## Token cost

70 tokens per request, counted in our own format. Each adapter wraps it differently and each vendor counts differently, so rely on the numbers the agent prints. They cover the last request only.

## Exercises

1. Write a provider that returns canned replies, and test the loop with it.
2. Print the exact request each adapter sends for the same conversation, and compare them.
3. The Anthropic adapter fails if you switch to it in the middle of a conversation. Why? How would you fix it?
4. Add an `images` list to `ToolResult`, and a `read_image` tool that returns a PNG as base64. Change both adapters as in step 5. Ask a model that accepts images what a screenshot shows, then try one that does not.

## Where this lives in production

The [`sheru_ai`](../../packages/sheru-ai/src/sheru_ai/__init__.py) package. The format is in [`types.py`](../../packages/sheru-ai/src/sheru_ai/types.py), with one file for each adapter. It adds streaming, prompt cache points, costs, and errors sorted by what you can do about them. It keeps signed reasoning inside the message, which solves exercise 3. Images work as in step 5: [`files.py`](../../packages/sheru-coding/src/sheru_coding/files.py) recognizes them by their first bytes, and a model's profile says whether it can see them.

Next: [Hooks and permissions](../05_hooks/README.md)
