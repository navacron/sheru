# 12. Compaction

## Problem

Chapter 11's agent knows when the next request will not fit, and stops. That is better than sending a request the server would cut, but the task is left half done. Long tasks are exactly the ones that need many tool calls: reading forty reports, fixing a test suite one failure at a time. Each call adds its result to the conversation, and the conversation only grows.

The agent needs to make room and carry on, without losing what the task is or what it has found.

## Idea

Most of a coding conversation is tool results, and most of them have done their job. Once the model has read a file and said what it found, it rarely needs all 300 lines again; if it does, it can read the file again. So shorten in two steps, the cheap one first:

![A conversation too long for the window holds your task, calls, large results and a recent part. Step 1 elides: old results become one line each, such as [read: 300 lines elided], and calls stay with their results. If the conversation is still above 60% of the usable window, step 2 asks the model to summarize everything before the recent part under four headings, Goal, Done, State and Next. The recent part is never touched, and results the model has not yet seen stay whole. A summary that fails or is cut off is thrown away, and the kept replies lose their old token counts.](images/compaction.svg)

1. **Elide.** Replace each old tool result with one line saying what it was: `[read {"path": "a.txt"}: 301 lines elided]`. The model's own replies stay, and they usually say what it concluded. This costs nothing and keeps every message.
2. **Summarize.** If the conversation is still above 60% of the usable window, ask the model to summarize everything before the recent part, under fixed headings: Goal, Done, State, Next. The summary replaces those messages.

Some rules hold throughout:

- **A call and its result stay together.** Every vendor rejects a tool result whose call is missing. Where the conversation is cut, the cut moves back to a message that is not a result.
- **The recent part is never touched.** The last stretch of the conversation, here up to a third of usable, is what the model is working on.
- **Unseen results stay whole.** If the conversation ends with results the model asked for and has not read yet, they are kept, however large. Eliding them would make the model ask again, forever.
- **A failed summary is thrown away.** If the summary request fails or is cut off at its length limit, the conversation is kept as it is. Half a summary loses more than it saves.
- **A second summary updates the first.** It is given the earlier summary and the messages since, so the goal written down at the start survives.

## Code

This chapter starts from chapter 11's `agent.py`.

**1. Two more numbers in the budget.**

```python
        self.recent = min(20_000, self.usable // 3)
        self.summarize_above = self.usable * 6 // 10
```

For a 32K window that is 9,557 tokens of recent part, and summaries above 17,203.

**2. Where the recent part starts.** Walk back from the end until `keep` tokens are used, then move the start so it does not fall on a result:

```python
def recent_start(messages: list["Message"], keep: int) -> int:
    total, start = 0, len(messages)
    while start > 0 and total + size(messages[start - 1]) <= keep:
        start -= 1
        total += size(messages[start])
    if messages and isinstance(messages[-1], ToolResult):
        asked = [i for i, m in enumerate(messages) if isinstance(m, Assistant) and m.tool_calls]
        start = min(start, asked[-1]) if asked else start
    while 0 < start < len(messages) and isinstance(messages[start], ToolResult):
        start -= 1  # take in the reply that made the call
    return start
```

The middle part is the unseen-results rule. Its first version had no `if messages and ...`: it kept everything from the last tool call on, even after the model had answered. In a chat, where you write the next message, the last turn's results could then never be shortened. Writing this chapter's test for eliding found it, in the chapter and in Sheru; both were fixed.

**3. Eliding.** Each old result becomes one line naming its call:

```python
def elide(messages: list["Message"], keep: int) -> list["Message"]:
    start = recent_start(messages, keep)
    calls = {c.id: c for m in messages if isinstance(m, Assistant) for c in m.tool_calls}
    result = []
    for index, message in enumerate(messages):
        if index < start and isinstance(message, ToolResult) and not message.text.startswith("["):
            call = calls.get(message.call_id)
            what = f"{call.name} {call.arguments[:60]}" if call else "tool"
            lines = message.text.count("\n") + 1
            message = ToolResult(call_id=message.call_id, text=f"[{what}: {lines} lines elided]")
        result.append(message)
    return result
```

The result keeps its `call_id`, so the pair is intact. A result already starting with `[` was elided before, and is left alone.

**4. Summarizing.** The older part becomes a plain transcript, long results cut to 2,000 characters, sent with its own system prompt:

```python
SUMMARIZER = (
    "You summarize a coding agent's conversation so it can carry on without it. Write these "
    "sections, briefly: ## Goal (the user's request, in their words where possible), "
    "## Done (what was changed or found, with file names), ## State (what is true now: what "
    "works, what fails), ## Next (what remains). Keep exact names, paths, numbers and errors."
)
```

Fixed headings make summaries alike from one compaction to the next, and make it easy to see what one left out. `summarize` returns `None` unless the reply finished normally:

```python
    choice = response.choices[0]
    if choice.finish_reason != "stop" or not (choice.message.content or "").strip():
        return None
```

If the older part starts with an earlier summary, the request says "Update this summary to cover the conversation since", with the summary attached, rather than summarizing a summary.

**5. The hook, and a trap.** `Compactor` is chapter 11's budget, which shortens instead of refusing:

```python
    async def before_request(self, messages):
        if estimate(messages) <= self.budget.usable:
            return messages
        shorter = await self.shorten(messages)
        return await super().before_request(shorter)  # still too long: stop, as chapter 11 did
```

Shortening ends with `without_counts`:

```python
def without_counts(messages: list["Message"]) -> list["Message"]:
    return [m.model_copy(update={"usage": Usage()}) if isinstance(m, Assistant) else m for m in messages]
```

Chapter 11's estimate trusts the server's count in the last reply. But that reply counted the long conversation, before it was shortened. Trusted, it makes the short conversation still look full, so every request shortens it again, and summarizes again. Sheru had exactly this bug: after `/compact`, it reported "807 → 807 tokens". Clearing the counts makes the estimate count characters until the next reply brings a fresh count.

**6. The loop keeps the shorter conversation.** Chapter 11's loop sent what the hooks returned but kept its own list. Now the hooks' list replaces it:

```python
        if sending is not messages:
            messages[:] = sending
            on_replace(messages)
```

Without this, every request would start again from the full history. `on_replace` rewrites `.chapter12.jsonl`, since an append-only file cannot take a shorter conversation any other way. [Chapter 13](../13_sessions/README.md) does better: it keeps the original messages and records the compaction.

**7. `/compact [focus]`.** Summarizes now, with a smaller recent part, and passes the focus to the summarizer: `/compact keep the failing test names`.

## Try it

Start a model server first ([setup](../README.md#setup)), and measure it with chapter 9's `check`. Then make a task that cannot fit in 32K: Sheru's [`field-reports`](../../evals/local/field-reports) eval task writes forty incident reports, about 47,000 tokens in all.

```bash
REPO=$PWD                       # run this line in the repository
mkdir -p /tmp/sheru-12 && cd /tmp/sheru-12
python "$REPO/evals/local/field-reports/environment/app/make_reports.py" reports
uv run --project "$REPO" "$REPO/chapters/12_compaction/agent.py"
```

1. Paste the task from [`instruction.md`](../../evals/local/field-reports/instruction.md), and add `Read each report in full, one at a time.` Watch for `[Context: old tool results elided ...]` as it reads. Type `/context` when it is done: tool results are now small. Without that last sentence, a model with a shell may not read them all: in Sheru's own evals, Qwen read five, saw that the reports reuse phrases, and found the rest with `grep`. That is a good strategy, and it is why tasks that truly need compaction are hard to write.
2. In a new session, ask about one report, then another, then `/compact keep the report numbers`, then `Which reports did we discuss?`.
3. Set `context_window = 8192` in `model.toml` and repeat 1. With so little room, summaries happen often. Read `.chapter12.jsonl` afterwards: the first message is a summary. Is your goal still in it?

## Token cost

Nothing per request: 339 tokens, as in chapters 9 and 11. Compaction costs when it happens:

- **Eliding** is free, and makes every later request smaller.
- **A summary** is one extra request: the older part as a transcript, up to about three quarters of the usable window, and a reply of at most 4,096 tokens.
- **The prompt cache restarts** after either, because the start of the conversation changed. The next request is read in full. This is why compaction waits until it is needed, rather than tidying as it goes.

Sheru measures whether the summary step is worth it, against eliding alone, in [ablation 003](../../evals/ablations/003-summaries.md).

## Exercises

1. Elide by age instead of size: keep the last N results whole, whatever their length. Which is better for a task that reads one huge log and then edits small files?
2. Ask the summarizer for a fifth heading, `## Files`, listing every file read or changed with one line about each. Does the model re-read fewer files after a compaction?
3. Make the agent re-run an elided call when the model asks for its result again, without a tool call: when a reply says "the output of ... was elided", look the call up and run it. Is that better than letting the model call the tool itself?

## Where this lives in production

[`sheru_coding/context.py`](../../packages/sheru-coding/src/sheru_coding/context.py) has the same steps, with the same names: `recent_start`, `elide` (with `describe` for the one line), `transcript`, `summarize` with the `SUMMARIZER` prompt, `with_summary` and `without_counts`. `ContextManager` is the hook. It also has `on_overflow`, for when the server says a request was too long after all: it shortens harder, with half the recent part, and the loop retries once. And it notifies the chat, which prints each step.

The loop's part, adopting the shorter list, is `_replace` in [`sheru_agent/loop.py`](../../packages/sheru-agent/src/sheru_agent/loop.py). It also removes thinking from edited history, and emits a `HistoryReplaced` event. Sessions listen for that event and save the new conversation as one entry, keeping the old messages too.

`/compact [focus]` is `CodingAgent.compact`. `SHERU_SUMMARIES=0` turns the summary step off, leaving caps and eliding, so the two can be compared on the same tasks.

Next: [Sessions](../13_sessions/README.md). The conversation survives a crash, and can branch.
