# 13. Sessions

## Problem

Since chapter 6 the agent has saved its conversation to a file, one message per line, and continued from it when started again. That was enough for a short chat. For long work it falls short in three ways:

- **Compaction rewrites history.** Chapter 12 had to write the file again after each compaction, so the original messages were lost. If a summary left out something important, there is no way to get it back.
- **A crash can leave a call without its result.** If the agent is killed while a command runs, the file ends with a reply that calls a tool, and no result. Every server rejects that conversation, so it cannot be continued. A crash while a line is being written leaves half a line, which cannot be read at all.
- **There is no going back.** Often the best way out of a bad turn is to return to where things were fine and ask differently. With a flat list, going back means deleting the later messages.

## Idea

Make the file a tree of entries that is only ever appended to.

![Each line of the session file is an entry pointing to the one before it: your message, a reply, your second message, a reply that calls bash, its result, and then a compaction entry holding a summary, after which the old entries stay. Going back with /tree 2, to before your second message, starts a branch from the first reply: a new message and a reply, which is now the head. Loading walks back from the head and applies compactions; a call left without a result by a crash gets one saying it was interrupted. Nothing is ever rewritten: the file only grows.](images/sessions.svg)

- **Each entry points to its parent**, the entry before it in its conversation. The newest entry of the current conversation is the **head**.
- **The conversation is the path from the head back to the start.** Loading walks that path.
- **A compaction is one more entry**, holding the conversation that replaces the path so far. The messages it replaced stay in the file.
- **Going back moves the head** to an earlier entry. The next message's parent is that entry, so a branch grows from there, and the old branch stays.
- **Loading repairs what a crash can leave**: a call without a result gets one saying it was interrupted, and a half-written last line is dropped.

Because nothing is rewritten, a crash can only lose the entry that was being written. Everything before it is safe.

## Code

This chapter starts from chapter 12's `agent.py`. Chapter 6's `save` and `load` are replaced by a `Session`.

**1. An entry.** Pydantic, as in chapter 6, so each line is checked when it is read back:

```python
class Entry(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex[:8])
    parent: str | None
    kind: Literal["message", "compaction", "head"]
    message: Message | None = None  # kind "message"
    messages: list[Message] = []  # kind "compaction": the conversation that replaces the path
    head: str | None = None  # kind "head": continue from this entry, as /tree does
```

`Message` is chapter 6's union of `User`, `Assistant` and `ToolResult`, so Pydantic picks the right class for each saved message by its `role`.

**2. Appending.** Every change is one line at the end of the file, written before anything else happens:

```python
    def _append(self, entry: Entry) -> Entry:
        with self.path.open("a") as file:
            file.write(entry.model_dump_json() + "\n")
        self._apply(entry)
        return entry

    def add(self, message: Message) -> None:
        self._append(Entry(parent=self.head, kind="message", message=message))

    def replace(self, messages: list[Message]) -> None:
        self._append(Entry(parent=self.head, kind="compaction", messages=list(messages)))
```

`add` and `replace` have the shapes of chapter 12's `on_message` and `on_replace`, so the loop passes them along unchanged.

**3. Loading walks back from the head.**

```python
    def path_to_head(self) -> list[Entry]:
        entries, current = [], self.head
        while current is not None:
            entry = self.entries[current]
            entries.append(entry)
            current = entry.parent
        return entries[::-1]

    def messages(self) -> list[Message]:
        messages: list[Message] = []
        for entry in self.path_to_head():
            if entry.kind == "message" and entry.message is not None:
                messages.append(entry.message)
            elif entry.kind == "compaction":
                messages = list(entry.messages)
        return answered(messages)
```

A compaction entry replaces everything before it on the path. Entries on other branches are never visited.

**4. Going back.** A `head` entry moves the head. It is a move, not part of any conversation, so it has no parent:

```python
    def go_back(self, entry: Entry) -> None:
        self._append(Entry(parent=None, kind="head", head=entry.parent))
```

`/tree` lists your messages on the current path; `/tree 2` moves the head to just before your second message. Your next message takes its place.

**5. Repairing a crash.** After every reply that calls tools, the results should follow. Any call without one gets a result saying what happened:

```python
        for call in message.tool_calls:
            if call.id not in found:
                result.append(ToolResult(call_id=call.id, text=INTERRUPTED))
```

The model then knows the command may or may not have finished, and can check. Chapter 8 already did this for Ctrl+C, in a `finally` block. A crash, such as `kill -9` or a power cut, runs no `finally`, so the repair happens when the session is loaded instead.

A crash while writing leaves half a line. Only the last line can be half-written, so only the last line is forgiven; damage anywhere else is reported, not hidden:

```python
                except ValidationError:
                    if number < len(lines):
                        raise
                    print(f"[Ignored the last line of {path.name}: it was not finished]")
```

## Try it

Start a model server first ([setup](../README.md#setup)). This agent works in the folder you start it from:

```bash
REPO=$PWD                       # run this line in the repository
mkdir -p /tmp/sheru-13 && cd /tmp/sheru-13
uv run --project "$REPO" "$REPO/chapters/13_sessions/agent.py"
```

1. Ask `Run sleep 60, then echo done`. While it waits, kill the agent from another terminal with `pkill -9 -f 13_sessions/agent.py`. Start it again and ask `What happened to the last command?` It got the interrupted result, so it knows.
2. Ask three things in turn, then `/tree`, then `/tree 2`, then ask something else. Start the agent again: it continues the new branch. Open `.chapter13.jsonl`: the old branch is still there.
3. Make a long conversation and `/compact` it. Every original message is still in the file, above the compaction entry. Write a short script that prints the messages a compaction replaced.

## Token cost

None. A session changes what is kept on disk, not what is sent. The interrupted result after a crash is one short message.

The file grows faster than before, because a compaction entry holds a whole conversation. For a long session that can be a few megabytes. Production stores it in a database, for this and other reasons below.

## Exercises

1. Write `fork`: copy the path to the head into a new session file, so two attempts at the same task can go on separately.
2. Add `/tree` output that shows branches, not only the current path: for each of your messages, how many other branches start just before it.
3. Save usage too: an entry of kind `usage` after each reply, with its tokens. Then print the session's total cost. Which branch was most expensive?

## Where this lives in production

[`sheru_coding/sessions.py`](../../packages/sheru-coding/src/sheru_coding/sessions.py) keeps the same tree in SQLite, in one file for all sessions, `~/.local/share/sheru/sessions.db`, readable only by you. Sessions can hold secrets that a command printed. Its tables:

- `sessions`: one row per session, with its folder, a title taken from your first message, and `head_id`.
- `entries`: `id`, `session_id`, `parent_id`, `kind` (`message`, `compaction` or `usage`) and `data`, the JSON.

A database rather than a file, because Sheru needs to find the latest session in a folder, list sessions, and delete one, and because a transaction is never half written. Moving the head is a column update, not an entry. `answered` is the same repair.

`Recorder` saves a running agent's events as they happen: `MessageAdded` as a message, `HistoryReplaced` as a compaction, and `TurnEnd` as usage. The CLI passes `Recorder.record` as part of its `emit`, so the agent knows nothing about sessions.

In the CLI, `sheru -c` continues the latest session in this folder, `sheru -r ID` a given one, in chat or print mode, and `sheru sessions list|show|delete` manages them. `/tree` and `/tree N` work as here.

Sheru's evals check resuming under a real crash: with `SHERU_INTERRUPT_AFTER=3`, the [Harbor adapter](../../evals/harbor_agent.py) kills Sheru with SIGKILL after three tool calls, then runs `sheru -c` to finish the task. [`run_resume.sh`](../../evals/run_resume.sh) runs every tier 1 task that way.

Next: [Skills and memory](../14_skills/README.md). Knowledge the agent loads only when it needs it.
