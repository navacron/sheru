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

![The loop speaks only our format; one adapter per vendor translates it](images/one-format.svg)

## Code

**1. Our format** is a few small classes. A provider is any function that takes the system prompt, messages and tools, and returns an `Assistant`.

**2. `openai_provider`** turns arguments into JSON strings and back. Small models sometimes write invalid JSON. `parse` then returns `{}`, and the tool replies with an example of what it expected.

**3. `anthropic_provider`** groups all results of a turn into one user message. It also keeps each original reply, because Anthropic signs its reasoning and expects it back unchanged.

**4. The loop** now has no vendor in it:

```python
reply = ask(SYSTEM, messages, TOOLS)
```

This version does not show text as it arrives, to keep the translation easy to see.

**5. Images** show why our own format pays off. Run with `SHERU_IMAGES=1` and the agent gets a second tool, `look`, which returns a PNG file. In our format that is one more field:

```python
@dataclass
class ToolResult:
    call_id: str
    text: str
    images: list[str] = field(default_factory=list)  # PNG files, base64-encoded
```

The loop does not change. Each adapter decides how to send the image, and here the two vendors really differ:

![How each adapter sends an image from a tool](images/image-routing.svg)

- **Anthropic** accepts images inside a tool result, so the adapter puts the image next to the text.
- **OpenAI-style servers** accept images only in user messages. So the adapter sends the tool's text as usual, holds the images back, and adds one user message with them after the turn's last tool result. Nothing may come between an assistant's tool calls and their results.

`look` is offered only when you ask for it. A model that cannot see images would get a picture it cannot read, and many servers reject the request outright.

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

With `SHERU_IMAGES=1`, on a model that accepts images, put a screenshot in the working folder first (the agent prints its path), then:

4. `Look at shot.png and describe it in one sentence.` Watch for the `look` line. Then ask for the same with a text file, and read the error it gets.

## Token cost

70 tokens per request, counted in our own format, or 116 with `look` added. An image costs extra each time it is sent: Claude counts about one token per 28×28-pixel square, so a 640×480 screenshot is about 400 tokens. Each adapter wraps it differently and each vendor counts differently, so rely on the numbers the agent prints. They cover the last request only.

## Exercises

1. Write a provider that returns canned replies, and test the loop with it.
2. Print the exact request each adapter sends for the same conversation, and compare them.
3. The Anthropic adapter fails if you switch to it in the middle of a conversation. Why? How would you fix it?
4. Let `look` accept JPEG files too. Which lines change: the tool, the adapters, or both?
5. With images on, every later request sends the same picture again. Write down how many tokens a conversation with three screenshots costs after ten turns. What could you do about it?

## Where this lives in production

The [`sheru_ai`](../../packages/sheru-ai/src/sheru_ai/__init__.py) package. The format is in [`types.py`](../../packages/sheru-ai/src/sheru_ai/types.py), with one file for each adapter. It adds streaming, prompt cache points, costs, and errors sorted by what you can do about them. It keeps signed reasoning inside the message, which solves exercise 3. Images work as in step 5. In production `read` returns them, not a separate tool: [`files.py`](../../packages/sheru-coding/src/sheru_coding/files.py) recognizes four formats by their first bytes, refuses files over 5 MB, and tells a model that cannot see images so, instead of sending one. A model's profile says whether it can see them, and `sheru doctor` checks. You can also attach an image to your own message in `sheru`'s chat, by dropping the file on the terminal or with `/paste`. A terminal can only send text, so a dropped file arrives as its path, and [`attach.py`](../../packages/sheru-cli/src/sheru_cli/attach.py) turns that path back into an image. In a user message both vendors accept images directly, so the adapters need no trick there.

Next: [Hooks and permissions](../05_hooks/README.md)

**A third provider, later.** Sheru itself later needed a third adapter, for OpenAI's own models. They call tools only through OpenAI's newer Responses API, not the Chat Completions format this chapter uses. The interface did not change: `OpenAIResponsesProvider` turns the same messages into Responses items, and the loop never knew ([proposal 07](../../docs/proposals/07-openai-responses.md)).

