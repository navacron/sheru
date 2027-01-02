# 15. Two models

## Problem

A small local model is free and private, and it is fast enough for most steps of a task: reading files, running tests, making a small edit. It is weak at the steps that decide how the task goes. It picks a wrong plan and follows it for twenty turns, it cannot tell why a test still fails, or it stops before the work is done. A large hosted model makes those decisions better, and costs money for every token, including tokens for all the easy steps.

Most of the value of the stronger model is in a few moments of a task. Paying it for every step wastes money.

## Idea

Give the working model one more tool, `advisor`. Calling it sends the conversation so far, and an optional question, to a stronger model. That model has no tools: it cannot read files or run anything, only advise. Its reply comes back as the tool's result, and the working model carries on.

![The working model, cheap or local, does the work with its tools: read, write, edit, bash, and advisor. When it calls advisor, the conversation so far and its question go to a stronger model that has no tools. Its advice comes back as the tool's result. At most three advisor calls per user message.](images/advisor.svg)

The working model decides when to ask. The prompt suggests three moments: before a hard change, when it is stuck, and before it finishes. The stronger model is paid only for those calls, and each call is a single request with no tool loop.

This is one way to combine two models. Anthropic's [advisor tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/advisor-tool) runs the same pattern inside its API, for Claude models only. Here it runs in the client, so any two models can be paired: a local model with a hosted one, or a small local model with a larger one on the same computer. Another way, not covered here, is to send each request to a model chosen by how hard it looks.

Three rules keep it safe and cheap:

1. **A limit.** At most three calls per user message, so a confused model cannot call the advisor again and again.
2. **Asked once.** If the advisor is on another server, the conversation leaves your computer, including every file the agent has read. The agent asks you once, at the first call.
3. **Counted apart.** The two models have different prices, so their tokens are reported separately.

## Code

This chapter starts from chapter 14's `agent.py`.

**1. The tool's arguments.** One optional field. The docstring is the tool's description, as in chapter 2:

```python
class Advice(BaseModel):
    """Ask the advisor, a stronger model, for advice on the task. It sees the conversation."""

    question: str = Field("", description="What you want to know, if anything in particular")
```

**2. Asking.** `Advisor.ask` turns the conversation into text with chapter 12's `transcript`, the same text the summarizer reads, and sends it with no tools:

```python
        conversation = transcript(self.messages)
        content = f"# Conversation\n\n{fit(conversation, room - len(question))}"
        content += f"\n\n# The agent asks\n\n{question}"
        try:
            response = await self.client.chat.completions.create(
                model=self.profile.model,
                messages=[
                    {"role": "system", "content": ADVISOR_SYSTEM},
                    {"role": "user", "content": content},
                ],
                max_tokens=min(ADVISOR_REPLY_TOKENS, budget.reserve),
                extra_body=self.profile.extra_body,
            )  # no tools: the advisor advises, and the working model acts
        except Exception as error:  # a failed call is a tool error, not the end of the run
            return f"Error: the advisor failed: {type(error).__name__}: {error}"
```

`self.messages` is the agent's own list, so the advisor always sees the conversation as it is now. A failure becomes a tool error, as in chapter 2: the working model reads it and carries on alone.

**3. Fitting the window.** The advisor's window may be smaller than the conversation. `fit` keeps the start, which holds the task, and the end, which holds the latest work, and leaves out the middle:

```python
def fit(text: str, chars: int) -> str:
    if len(text) <= chars:
        return text
    head = min(4_000, chars // 4)
    gap = "\n[... the middle of the conversation is left out ...]\n"
    return text[:head] + gap + text[-(chars - head - len(gap)) :]
```

**4. The limit and the question.** Before sending, `ask` checks both rules:

```python
        if self.allowed is None:
            self.allowed = self.confirm()
        if not self.allowed:
            return "Error: the user did not allow the advisor. Continue without it."
        if self.calls >= self.max_calls:
            return f"Error: the advisor was asked {self.calls} times for this message already."
```

The chat loop calls `advisor.new_message()` before each of your messages, which sets `calls` back to 0. `confirm` is set only when the advisor's address is not `localhost`, and only in a chat: `run` mode has no one to ask, so setting `SHERU_ADVISOR_BASE_URL` for a `run` is your consent.

**5. One more tool.** Tools have been a registry since chapter 2, so adding one is two lines:

```python
def add_advisor(advisor: Advisor) -> None:
    REGISTRY["advisor"] = (Advice, advisor.ask)
    TOOLS.append(describe("advisor", Advice))
```

`advisor.ask` takes `(args, cwd)`, like every other tool, so the loop runs it with no changes. Permissions let it through without asking, since it changes nothing, and the advisor asks its own question before any data leaves. With no `SHERU_ADVISOR_MODEL`, the tool and its prompt lines are not added, so requests are exactly those of chapter 14.

## Try it

Start a model server first ([setup](../README.md#setup)). Pull a second, larger model for the advisor. With Ollama:

```bash
ollama pull qwen3:32b           # or any larger model that fits your computer
REPO=$PWD                       # run this line in the repository
mkdir -p /tmp/sheru-15 && cd /tmp/sheru-15 && git init -q
printf 'def mean(xs):\n    return sum(xs) / len(xs) + 1\n' > stats.py
SHERU_ADVISOR_MODEL=qwen3:32b uv run --project "$REPO" "$REPO/chapters/15_two_models/agent.py"
```

1. The agent lists `advisor: qwen3:32b` at the start. Ask `Fix the bug in stats.py. Ask the advisor to check your fix before you finish.` Watch for `[advisor]` and the advice that comes back. After the reply, the agent prints the advisor's tokens apart from its own.
2. Ask for something easy, such as `What files are here?`. A model that follows the prompt will not call the advisor for this.
3. Use a hosted advisor. Any OpenAI-compatible server works. With OpenRouter, for example:

   ```bash
   SHERU_ADVISOR_BASE_URL=https://openrouter.ai/api/v1 SHERU_ADVISOR_API_KEY=$OPENROUTER_API_KEY \
   SHERU_ADVISOR_MODEL=anthropic/claude-sonnet-5.5 \
     uv run --project "$REPO" "$REPO/chapters/15_two_models/agent.py"
   ```

   Check the model's name in OpenRouter's list first. At the first advisor call, the agent asks whether to send the conversation there. Answer `n`: the tool returns an error, and the working model carries on alone.

## Token cost

Measured with the `o200k_base` tokenizer:

| What | Tokens |
|---|---|
| Every request, no advisor | 339, as in chapter 14 |
| The advisor's prompt lines, per request | 44 |
| The `advisor` tool's description, per request | 81 |
| The advisor's own system prompt, per advisor call | 77 |

With an advisor, each request of the working model carries 125 more tokens. Each advisor call costs the whole conversation as input, at the stronger model's price, plus at most 1,500 tokens of advice. A task that calls the advisor three times, with conversations of about 10,000 tokens, sends the stronger model about 30,000 tokens of input. Running the whole task on that model would send it every request: often ten times more.

Whether the advice is worth its cost is a question for measurement, not for this chapter. [Ablation 004](../../evals/ablations/004-advisor.md) measures it, on the same tasks with and without an advisor.

## Exercises

1. The advisor sees `transcript`, which cuts each tool result at 2,000 characters. Give it full results when they fit. Does the advice get better, and how much more does it cost?
2. Count advisor calls by when they happen: before the first edit, after a failed test, or just before the final answer. Which calls change what the working model does next?
3. Let the advisor reply with a short plan as a numbered list, and show it to the user as well as to the model. Does seeing the plan help you follow the work?

## Where this lives in production

[`sheru_coding/advisor.py`](../../packages/sheru-coding/src/sheru_coding/advisor.py) has `Advisor` and `AdvisorChoice`, with the same rules: `max_calls` per user message, `fit` keeping the start and the end, no tools, and a failure returned as a tool error.

Production goes one step further than this chapter: the working model chooses what the advisor sees. The tool takes `files`, read from disk as they are now, `history` (`all`, `recent` or `none`) and `reply` (`short` or `long`), and its prompt lines suggest when to call it: to plan, sending the task's brief; to review code once it runs, sending those files; when stuck; and before finishing. Nothing is added behind the model's back, not even `AGENTS.md`, so the same tool serves a plan, a review and a final check. The advisor cannot review code it only sees cut to a few thousand characters in old tool calls, which is what the transcript alone gives it. The price is 268 tokens on each request instead of 125 (102 for the prompt lines, 166 for the tool), and files count as advisor input on the calls that send them. Calls are limited to 6 per user message, since a whole task is often one message ([spec 10](../../docs/specs/10-setup-and-advisor.md#the-advisor)). [`CodingAgent`](../../packages/sheru-coding/src/sheru_coding/agent.py) adds the tool and its prompt lines only when an advisor is chosen, so with none, requests are unchanged.

The advisor is chosen in `~/.config/sheru/config.toml`, by setup in the first chat, by `/advisor`, which lists every model your providers offer (`/advisor remove` takes it out), or by hand:

```toml
[advisor]
model = "anthropic/claude-sonnet-5-5"
max_calls = 6
```

`--advisor provider/name` and `--no-advisor` choose it for one run, and `/advisor`, `/advisor off` and `/advisor on` change it during a chat. Off takes the tool out of the request, so the model never sees a tool it may not use; the price is a new prompt cache at the next request, as when any tool is added or removed. Keys are kept apart from settings, in `~/.config/sheru/auth.json`, readable only by you. Settings are meant to be shown, copied and shared, as a bug report or a project's `.sheru/config.toml`; a key in the same file would travel with them. `sheru auth login` can also store `$NAME`, to read the key from the environment, or `!command`, to get it from a password manager, so the key need not be on disk at all ([spec 10](../../docs/specs/10-setup-and-advisor.md)).

Production asks before the first call when the advisor's provider differs from the working model's. Print mode has no one to ask, so it leaves such an advisor out and says so, unless `confirm = false` is set in `[advisor]`. The advisor's tokens and cost are in the chat's footer, and in an `advisor` key of the `--json` result.

Next: [subagents](../16_subagents/README.md), in chapter 16. A second agent, with a fresh context, as a tool.
