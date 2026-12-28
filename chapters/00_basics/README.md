# 0. Before you start

The chapters build a coding agent, one idea at a time. They assume basic Python, and nothing about language models. This page explains the words the other chapters use. It has no code to run: [chapter 1](../01_loop/README.md) starts with code.

## A model is a program you send text to

A language model takes text and continues it. You do not run it from your own code as a library. A **model server** runs it, and your program sends it a request over HTTP and reads the reply.

The server can be on your own computer, such as Ollama, LM Studio or `mlx_lm.server`, or a company's service, such as Anthropic's or OpenAI's. Most local servers accept requests in the same format as OpenAI's API, so the same code can talk to all of them. The chapters use that format, through the `openai` Python library, until [chapter 4](../04_providers/README.md) adds a second one.

## A conversation is a list of messages

A request holds the whole conversation so far, as a list of messages. Each message has a **role**, saying who wrote it:

| Role | Written by | For example |
|---|---|---|
| `system` | Your program, once, at the start | "You are a coding agent. Reply briefly." |
| `user` | The person | "How many Python files are here?" |
| `assistant` | The model | "There are three." |
| `tool` | Your program, after running a tool | The output of `ls` |

The first message is the **system prompt**. The model treats it as standing instructions for the whole conversation.

**The server remembers nothing between requests.** To ask a second question, you send the first question, its answer and the second question. Every request carries the whole conversation again. This one fact explains much of what the later chapters do.

## Tokens

Models do not read characters or words. They read **tokens**, pieces of text that are often a short word or part of a word. `print("hello")` is about four tokens. A useful rule for English and code is about four characters per token.

Everything is counted in tokens:

- **Speed:** a model writes a number of tokens per second.
- **Price:** a hosted model charges per million tokens, for what you send and, at a higher price, for what it writes.
- **Size:** see the context window, next.

Each reply says how many tokens its request had and how many it wrote, in a field called `usage`. The chapters print these counts, and each chapter's README says how many tokens it adds to every request.

## The context window

A model can only read so much at once. Its **context window** is the largest request it can take, in tokens, including room for its reply. A small local model may have 32,768 tokens. Some hosted models have a million.

Because every request repeats the conversation, the conversation grows towards the window with every message. A long task fills it. What to do then is the subject of [chapters 11](../11_context_budget/README.md) and [12](../12_compaction/README.md).

## Tools

A model only writes text. It cannot run a command or read a file. **Tool calling** lets it ask your program to.

With each request, your program sends a list of tool descriptions: a name, a sentence about what the tool does, and the arguments it takes, written in **JSON Schema**, a standard way to describe the shape of JSON data:

```json
{"type": "function",
 "function": {"name": "bash",
              "description": "Run a shell command and return its output.",
              "parameters": {"type": "object",
                             "properties": {"command": {"type": "string"}},
                             "required": ["command"]}}}
```

The model may then reply with a **tool call** instead of text: the tool's name, and its arguments as JSON text.

```json
{"role": "assistant",
 "tool_calls": [{"id": "call_1", "type": "function",
                 "function": {"name": "bash", "arguments": "{\"command\": \"ls *.py | wc -l\"}"}}]}
```

Your program runs the command and sends the output back as a `tool` message, with the call's `id`, so the model knows which call it answers:

```json
{"role": "tool", "tool_call_id": "call_1", "content": "3\n(exit code 0)"}
```

Then it asks the model again. Doing that in a loop, until the model answers with text, is what makes an agent. That is chapter 1.

Tool descriptions are part of every request, so each tool costs tokens every time, whether it is used or not.

## Words you will meet later

| Word | Meaning | First used |
|---|---|---|
| **Agent** | A program that lets a model call tools in a loop, until the task is done | [1](../01_loop/README.md) |
| **Streaming** | The server sends the reply in small pieces as it writes, so you can show text at once | [3](../03_events/README.md) |
| **Provider** | The company or server behind a model, and its request format | [4](../04_providers/README.md) |
| **Thinking**, or reasoning | Some models write their reasoning before the answer. Servers send it apart from the answer | [4](../04_providers/README.md), [7](../07_streaming/README.md) |
| **Hook** | A place where other code can step in around the loop | [5](../05_hooks/README.md) |
| **Chat template** | How a local server turns the list of messages into the one text the model reads. A poor template makes tool calls unreliable | [9](../09_models/README.md) |
| **Prompt cache** | A server keeps the work it did for the start of the last request. If the next request starts the same way, that work is reused: faster, and often cheaper | [7](../07_streaming/README.md), [11](../11_context_budget/README.md) |
| **Benchmark** | A set of tasks with hidden tests, to measure an agent | [10](../10_evals/README.md) |
| **Compaction** | Making a long conversation shorter, so it fits in the window | [12](../12_compaction/README.md) |

## Running the chapters

You need [uv](https://docs.astral.sh/uv/), a tool that installs Python and a project's libraries. In the repository, `uv run chapters/01_loop/agent.py` runs a chapter with the libraries it needs; the first run installs them. From chapter 5 on, the agent works in the folder you start it from, so the READMEs run it from a scratch folder with `uv run --project "$REPO" ...`, which tells uv where the libraries are.

You also need a model server: see [setup](../README.md#setup).

Next: [The loop](../01_loop/README.md)
