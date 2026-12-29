# 11. The context budget

## Problem

Chapter 9's agent sends the whole conversation with every request, and the conversation only grows. Read a few large files, run a test suite with long output, and the request no longer fits in the model's context window.

What happens then depends on the server, and none of it is good:

- Some reject the request with an error, and the run ends.
- Some quietly drop the start of the conversation, including your task. The model carries on without knowing what it was asked to do. Chapter 9's `check` exists because of these.
- Some accept the request but leave no room for the reply, which is cut off after a few words.

Chapter 9's agent printed a warning at 80% and hoped. It cannot do better, because it does not know how much of the window it is using, or how much the next request will need.

## Idea

Treat the window as a budget, and account for every part of each request before sending it.

![A request is a bar of 32,768 tokens: the fixed system prompt and tools, about 339 tokens; the conversation so far, counted exactly by the server in the last reply's usage; newer messages, estimated at four characters a token; free space; and 4,096 tokens kept for the reply. Usable is everything but the reply, 28,672 tokens, and a request above that is not sent. One tool result may take at most an eighth of usable: a command keeps its end, a file its start. Keeping the start of each request the same lets the server reuse work for a prefix it has seen.](images/budget.svg)

Three rules come out of the picture:

1. **Keep room for the reply.** A request whose input fills the window leaves the model nothing to answer with. So part of the window, the **reserve**, is never used for input. What is left is **usable**.
2. **No single result may take over.** One `cat` of a large log can fill the window by itself. Each tool result is capped to a share of usable, here an eighth.
3. **Count before sending.** If the next request would not fit, do not send it. This chapter stops with a clear message; [chapter 12](../12_compaction/README.md) shortens the conversation instead.

Counting needs a token count, and there are two sources. The server's count is exact: every reply's `usage` says how many tokens its request had. But it arrives only after a request. For messages added since, such as tool results, the agent has to estimate. Four characters per token is a common rule of thumb for English and code.

**Keeping the prefix stable.** Most servers keep the work they did for the start of the last request, the **prompt cache**. If the next request begins with exactly the same tokens, that work is reused. This makes requests faster, and on Anthropic's API cached input costs a tenth as much. A conversation that is only ever appended to keeps the cache. Change anything near the start, such as a time stamp in the system prompt, and every request is read from scratch.

## Code

This chapter starts from chapter 9's `agent.py`. The `check` command stays in chapter 9: use it to measure your model before relying on the numbers here.

**1. A budget, worked out from the profile.** Chapter 9's `Profile` knows the window and the longest reply. The budget shares the window out:

```python
class Budget:
    def __init__(self, profile: "Profile") -> None:
        self.window = profile.context_window
        self.reserve = min(profile.max_output_tokens, 16_384, self.window // 4)
        self.usable = self.window - self.reserve
        self.result_chars = self.usable // 8 * CHARS_PER_TOKEN
```

For a 32,768-token window and 4,096-token replies, usable is 28,672, and one result may have 14,336 characters. The reserve is capped at a quarter of the window, so a model that claims very long replies cannot leave too little room for input.

**2. Estimate the next request.** Look back for the last reply with a count, and estimate only what came after it:

```python
def estimate(messages: list["Message"]) -> int:
    for index in range(len(messages) - 1, -1, -1):
        message = messages[index]
        if isinstance(message, Assistant) and message.usage.input_tokens:
            counted = message.usage.input_tokens + message.usage.output_tokens
            return counted + sum(size(m) for m in messages[index + 1 :])
    return fixed_tokens() + sum(size(m) for m in messages)
```

The reply's own tokens are added because the reply is part of the next request. `size` counts a message's characters, divides by four, and adds four for the message's framing. Before the first reply nothing has been counted, so the system prompt and tool definitions are estimated too: that is `fixed_tokens()`.

**3. A new kind of hook, `before_request`.** Chapter 5's hooks act around tool calls. A budget has to act before each request, so `Hooks` gains a method, and the loop calls it:

```python
    while True:
        sending = messages
        for hook in hooks:
            sending = await hook.before_request(sending)
        reply = await ask(client, profile, sending, show)
```

A hook returns the messages to send. This chapter's hook returns them unchanged or refuses; chapter 12's returns a shorter list.

**4. The budget as a hook.** It replaces chapter 5's `OutputCap`, whose 10,000 characters were the same for every model. Now the cap follows the window: a model with 128K of context may see longer results than one with 8K.

```python
class ContextBudget(Hooks):
    async def after_tool(self, name: str, args: BaseModel, output: str) -> str:
        limit = self.budget.result_chars
        if len(output) <= limit:
            return output
        if name == "bash":  # for commands the end matters most: errors and exit codes
            return f"[First {len(output) - limit} characters cut]\n{output[-limit:]}"
        return f"{output[:limit]}\n[Cut at {limit} of {len(output)} characters]"

    async def before_request(self, messages: list["Message"]) -> list["Message"]:
        used = estimate(messages)
        if used > self.budget.usable:
            raise ContextFull(...)
        return messages
```

A command's output keeps its end, where errors and exit codes are. A file keeps its start, and the note tells the model how much was cut, so it can read on with `offset`.

`ContextFull` is raised before anything is sent, after the last tool result has been added, so the saved conversation stays valid. The chat prints the reason and waits for you.

**5. `/context`.** Type it in the chat to see the parts:

```python
def context_report(messages: list["Message"], profile: "Profile") -> str:
    parts = {
        "System prompt": len(SYSTEM) // CHARS_PER_TOKEN,
        "Tool definitions": len(json.dumps(TOOLS)) // CHARS_PER_TOKEN,
        "Your messages": sum(size(m) for m in messages if isinstance(m, User)),
        "Replies and tool calls": sum(size(m) for m in messages if isinstance(m, Assistant)),
        "Tool results": sum(size(m) for m in messages if isinstance(m, ToolResult)),
    }
```

In most coding sessions, tool results are by far the largest part. That is what chapter 12 works on.

**6. The test for a stable prefix.** `test_agent.py` checks that each request starts with exactly the previous one:

```python
    first, second = (r["messages"] for r in server.requests)
    assert second[: len(first)] == first
```

Any feature that edits earlier messages breaks this, and with it the cache. Chapter 12 has to, and it does so as rarely as it can.

## Try it

Start a model server first ([setup](../README.md#setup)), and measure it with chapter 9's `check`. This agent works in the folder you start it from:

```bash
REPO=$PWD                       # run this line in the repository
mkdir -p /tmp/sheru-11 && cd /tmp/sheru-11
uv run --project "$REPO" "$REPO/chapters/11_context_budget/agent.py"
```

1. Ask `Write a file numbers.txt with the numbers 1 to 20000, one per line`, then `Read numbers.txt`, then type `/context`. The tool results line is larger than everything else together. Look for `[Cut at ...]` in the read: the model can read on with `offset`.
2. Ask `Run seq 1 100000`. The output is cut from the start, so the model sees the last numbers and the exit code.
3. Write `context_window = 8192` to `model.toml`, delete `.chapter11.jsonl`, and start again. Ask `Write five files, a.txt to e.txt, each with the numbers 1 to 3000, one per line. Then read each of them in full`. Partway through the reading, the agent stops with `[The next request needs about ...]`, instead of sending a request the server would cut.

## Token cost

339 tokens per request, as before: the budget changes what is sent, not the prompt. Measured with the `o200k_base` tokenizer, from the `tiktoken` library: a real token counter, used by OpenAI's recent models. Other models split text a little differently. The four-characters rule estimates 303 for the same text, about 10% less. That is why the estimate is used only for the messages since the last count, and why the reserve has room to spare.

The cap can save a great deal. A 100,000-line `seq` produces about 590,000 characters; the model now sees 14,336 of them.

## Exercises

1. Put the time into `SYSTEM`, as `f"... It is {time.strftime('%H:%M:%S')}."`, built before each request. Watch the `cached` count in the footer after each reply. It falls to zero, because no request now starts like the one before.
2. Measure the four-characters rule on your own model: after a reply, compare `estimate` of the messages before it with the reply's `input_tokens`. How far off is it for code, and for prose?
3. Make the cap for `read` smaller than for `bash`, say a sixteenth of usable. A file can always be read on with `offset`; a command's output cannot be fetched again without running it again.

## Where this lives in production

[`sheru_coding/context.py`](../../packages/sheru-coding/src/sheru_coding/context.py) has the same parts. Its `Budget` adds `recent` and `summarize_above`, which chapter 12 explains. Its `size` counts an image as 1,600 tokens, since images are not text. Its `estimate` takes `fixed`, the system prompt and tools, from [`CodingAgent`](../../packages/sheru-coding/src/sheru_coding/agent.py), whose prompt also includes project instructions and skills.

Four characters a token turned out to be about 35% low for Qwen reading code and JSON, so Sheru's `learn` compares its estimate with the server's count after each reply and scales later estimates by that ratio, between 1 and 3. Without it, Sheru shortened the conversation far too often, and lost the prompt cache each time.

`ContextManager.after_tool` is this chapter's cap. When it cuts a result, it saves the whole output to a file and names the file in the result, so the model can search it instead of running the command again. In production a request that does not fit is shortened, not refused: chapter 12.

The hook is `before_request` in [`sheru_agent/hooks.py`](../../packages/sheru-agent/src/sheru_agent/hooks.py), with the same shape: it receives the messages and returns the ones to send. There is a second, `on_overflow`, for when the server says the request was too long after all, because an estimate can be wrong.

`/context` in Sheru's chat is [`show_context`](../../packages/sheru-cli/src/sheru_cli/main.py), using `CodingAgent.context_parts`. It also lists project instructions and the skills list separately.

The prefix stays stable because Sheru appends to the conversation and edits it only when it must shorten it.

Next: [Compaction](../12_compaction/README.md). The agent shortens the conversation instead of stopping.
