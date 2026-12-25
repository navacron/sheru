# 6. Typed messages

## Problem

Until now, the conversation has been a list of dictionaries, in the shape OpenAI's API wants. That works, but three things go wrong as an agent grows:

- **Nothing checks the data.** A server that leaves out a tool call's `id`, or a typo such as `"tool_call_ids"`, goes unnoticed until a later request fails, far from the cause.
- **You cannot save and resume.** Writing dictionaries to a file is easy. Reading them back and knowing which kind of message each one is takes code you have to write and trust.
- **The vendor's format spreads everywhere.** Chapter 4 fixed that with dataclasses, but a dataclass checks nothing: `ToolResult(call_id=None)` is accepted.

## Idea

Give each kind of message its own Pydantic class, and check data at the places where it enters the program: replies from the server, and lines read from a file. Inside the program, every message is then known to be well formed.

![Data from the model server and from the saved file is checked as it enters, becoming typed messages; the loop works only with those; they are converted to the server's format, or saved, as they leave](images/types.svg)

This chapter keeps chapter 5's tools and hooks, so it still asks before risky actions. Streaming and the second vendor are left out again: [chapter 7](../07_streaming/README.md) brings back streaming.

## Pydantic, a step further

[Chapter 2](../02_tools/README.md#code) introduced Pydantic: a class lists fields with types, creating an object checks them, and `model_validate_json` checks JSON text. This chapter uses four more features. They are most of what the Sheru packages use, so they are worth learning properly.

**1. A `Literal` field acts as a label.** `Literal["user"]` means "only the exact text `user`". With a default, the field fills itself in, so you never pass it:

```python
class User(BaseModel):
    role: Literal["user"] = "user"
    text: str

User(text="hi")                  # User(role='user', text='hi')
User(role="tool", text="hi")     # ValidationError: Input should be 'user'
```

**2. A union of labelled classes can be read back.** `Message = User | Assistant | ToolResult` is a plain Python type: "any of these three". Pydantic can check data against it, but a union is not a class, so it has no `model_validate`. `TypeAdapter` gives it one:

```python
MESSAGE = TypeAdapter(Message)
MESSAGE.validate_json('{"role":"tool","call_id":"call_1","text":"a.txt"}')
# ToolResult(role='tool', call_id='call_1', text='a.txt')
```

Pydantic tries each class. Only `ToolResult` accepts `role: "tool"`, so that is what comes back. If none fits, the error says why each one failed:

```text
3 validation errors for union[User,Assistant,ToolResult]
User.role
  Input should be 'user'
Assistant.role
  Input should be 'assistant'
ToolResult.call_id
  Field required
```

The last line is the real problem: a tool result without the call it answers.

**3. `model_dump_json` writes, and validation reads back.** Writing an object as JSON is one call, and the label is included, so reading it back gives the same class:

```python
Assistant(tool_calls=[ToolCall(id="call_1", name="bash", arguments='{"command": "ls"}')]).model_dump_json()
# {"role":"assistant","text":"","tool_calls":[{"id":"call_1","name":"bash","arguments":"{\"command\": \"ls\"}"}]}
```

`model_dump()` is the same without the last step: it gives a dictionary. `to_openai` uses `model_dump(exclude={"id"})` to turn a `ToolCall` into the `{"name": ..., "arguments": ...}` that OpenAI's format wants.

**4. Mutable defaults are safe.** In a dataclass, or a function signature, `tool_calls: list = []` is a classic bug: every object shares one list. Pydantic copies the default for each new object, so `tool_calls: list[ToolCall] = []` is correct. The Sheru packages rely on this, for example in `images: list[ImageBlock] = []`.

You have also been using Pydantic without knowing it: the `openai` library's reply objects are Pydantic models. That is why chapter 5 could call `reply.model_dump()`.

## Code

**1. Three message classes, plus `ToolCall`.** Each message has a `role` label. `ToolCall.arguments` stays as the JSON text the model sent, because `run_tool` checks it against the tool's own class, as in chapter 2.

**2. `from_openai` is where the server's data enters.** It builds an `Assistant` from the reply. If the server sent something that does not fit, such as a tool call with no `id`, it fails here, with an error that names the field.

**3. `to_openai` is where data leaves.** It uses `match`, which picks a branch by class: `case User():` means "if this message is a `User`". The loop never sees OpenAI's format.

**4. `save` and `load` are where the file is written and read.** Each message is one line of JSON, added as it happens. A file of one JSON object per line is called JSONL. Because each line is written at once, a crash loses at most the line being written.

**5. The loop takes `on_message`.** It calls it with each new message, and does not know that `main` uses it to save. A test passes a list's `append` instead.

## Try it

Start a model server first ([setup](../README.md#setup)). This agent works in the folder you start it from:

```bash
REPO=$PWD                       # run this line in the repository
mkdir -p /tmp/sheru-6 && cd /tmp/sheru-6
uv run --project "$REPO" "$REPO/chapters/06_types/agent.py"
```

1. `My name is Ada. Create notes.txt with a shopping list.` Quit with Ctrl+D, start it again, and ask `What is my name, and what did you write?` It answers from the saved conversation.
2. Look at `.chapter6.jsonl`. Each line is one message, with its `role`.
3. Edit the file: change one `"role":"tool"` to `"role":"robot"`, and start again. The program stops at once, with an error naming the line's problem, instead of sending a broken conversation to the server.

## Token cost

339 tokens per request, the same as chapters 2 and 5. Types change how the program holds the conversation, not what the model is sent.

## Exercises

1. Change `Message` to `Annotated[User | Assistant | ToolResult, Field(discriminator="role")]` and repeat "Try it" step 3. The error now names one class instead of three: Pydantic reads `role` first and only tries the class it names.
2. Quit with Ctrl+C while a command is running. Then start again. What does the server say about the saved conversation, and why? [Chapter 8](../08_async/README.md) makes sure this cannot happen.
3. Add a `created` timestamp to every message, with `Field(default_factory=...)`. Old files have no such field. What time do their messages get when loaded, and is that right? Saved data outlives the code that wrote it, so a new field needs a plan for old data.

## Where this lives in production

[`sheru_ai/types.py`](../../packages/sheru-ai/src/sheru_ai/types.py) has the same idea with more detail:

- **Messages:** `UserMessage`, `AssistantMessage` and `ToolResultMessage`, labelled by `role`.
- **Content blocks:** an assistant message holds a list of blocks, labelled by `type`: `TextBlock`, `ThinkingBlock` and `ToolCall`. `ToolCall.arguments` is already a dictionary there, because the provider adapter parses the JSON, and records a `parse_error` if it is invalid.
- **Stream events:** `TextDelta`, `ThinkingDelta` and `MessageDone`, the subject of [chapter 7](../07_streaming/README.md).
- **`ModelProfile`:** what Sheru knows about a model, the subject of [chapter 9](../09_models/README.md).
- **Properties:** `AssistantMessage.text` and `.tool_calls` are computed from the blocks with `@property`, so they are never stored twice.
- **`model_copy(update=...)`:** used in `without_thinking` to change a message by making a changed copy. Hooks can keep the old list, and nothing changes underneath them.

[`sheru_agent/events.py`](../../packages/sheru-agent/src/sheru_agent/events.py) uses the same pattern for events, labelled by `type`. `sheru --json` prints each one with `model_dump_json()`, which is why its output is easy to read back.

**When the packages use `BaseModel`, `@dataclass` or `Protocol`.** The rule is where the data goes:

- **`BaseModel`** for data that crosses a boundary: it is sent, received, saved or printed. Messages, events, tool arguments and profiles.
- **`@dataclass`** for objects that stay inside the program and hold things that cannot be saved, such as functions or connections. `AgentConfig` holds a provider, and `ToolContext` holds a callback.
- **`Protocol`** for "anything with these methods". `Provider` is any object with a `stream` method, and `Tool` any object with `spec`, `validate`, `is_sequential` and `run`. A class does not have to inherit from them to fit, which keeps the layers independent.

`FunctionTool[Args: BaseModel]` in [`sheru_agent/tools.py`](../../packages/sheru-agent/src/sheru_agent/tools.py) is chapter 2's `REGISTRY` entry, a class and a function, made into one object. The `[Args: BaseModel]` says that it works with any argument class, and lets a type checker see that the function receives that class.

Next: [Streaming from real servers](../07_streaming/README.md)
