# 16. Subagents

## Problem

Ask the agent "where is the config file read?" and it searches before it answers. It runs `rg`, reads three files that look likely, finds the wrong one, reads two more. The answer is one sentence, but the conversation now holds five files and a page of search results. They stay there for the rest of the session: every later request sends them again, and chapter 12's compaction has to throw them away sooner or later.

A small local model feels this first. With a window of 32,000 tokens, one search through a medium project can fill a third of it.

Most of what the agent read was only needed to find the answer. Once it is found, the parent needs the answer, not the search.

## Idea

Give the agent a `task` tool. Calling it starts a second agent, a **subagent** or **child**, with an empty conversation that holds only the prompt the parent wrote. The child runs the same loop with its own tools and its own window. It may read thirty files. When it stops calling tools, its final reply becomes the `task` call's result, and the child's conversation is thrown away.

![The parent agent calls the task tool with a prompt. A child agent starts with an empty conversation holding only that prompt, and its own tools: read and bash for explore, all four for worker. It may read thirty files, which stay in the child's context. Only its final answer, at most about 2,000 tokens, comes back to the parent as one tool result.](images/subagents.svg)

A fresh context is the feature. The child cannot see the parent's conversation, so the parent must say everything that matters in the prompt, and the tool's description tells it so. In return, the parent's conversation gains exactly one tool result per task, however much the child read.

There are two kinds of child, chosen by the `agent` argument:

| `agent` | Tools | For |
|---|---|---|
| `explore` | `read`, and `bash` for read-only commands | Finding things, answering questions about the code |
| `worker` | `read`, `write`, `edit`, `bash` | A self-contained change |

Four rules keep children safe and small:

1. **One level.** A child does not get the `task` tool, so it cannot start children of its own. A model that splits every task in two would otherwise never stop.
2. **Explore only reads, and never asks.** It uses chapter 5's read-only rule, but where the parent would ask you, the child is told no. You started one task; you should not get questions from an agent you never talked to. A worker does ask, through the parent's own permissions, so it can never do more than the parent.
3. **A turn limit.** At most 30 requests. A child that is lost stops, and the parent gets an error with the child's last words.
4. **A capped answer.** At most about 2,000 tokens come back. A child that pastes a whole file into its answer would undo the point.

The children's tokens are counted apart from the parent's, as the advisor's were in chapter 15, so you can see what the tasks cost.

## Code

This chapter starts from chapter 15's `agent.py`.

**1. The tool's arguments.** The docstring is the description, and it says the important thing: the child sees nothing else.

```python
class Task(BaseModel):
    """Hand a task to a fresh agent, which returns only its final answer.
    It does not see this conversation: put everything it needs in the prompt.
    explore only reads, for finding things; worker can also change files, for a self-contained
    change."""

    agent: Literal["explore", "worker"]
    prompt: str = Field(description="The whole task, with what the agent needs to know")
```

**2. The child's rules.** One hook, as in chapter 5. `before_request` counts turns; `before_tool` refuses tools the child was not given, and for `explore`, anything chapter 5's `needs_asking` would ask about:

```python
class ChildRules(Hooks):
    def __init__(self, cwd: Path, allowed: set[str], read_only: bool, turns: int) -> None:
        self.cwd, self.allowed, self.read_only, self.turns = cwd, allowed, read_only, turns

    async def before_request(self, messages: list["Message"]) -> list["Message"]:
        if self.turns == 0:
            raise TooManyTurns
        self.turns -= 1
        return messages

    async def before_tool(self, name: str, args: BaseModel) -> str | None:
        if name not in self.allowed:
            return f"this agent cannot use {name}"
        if self.read_only:  # chapter 5's read-only rule, with "no" instead of a question
            reason = needs_asking(self.cwd, name, args)
            if reason is not None:
                return f"an explore agent only reads, and this needs asking: {reason}"
        return None
```

Checking `allowed` here matters even though the child is only sent its own tool descriptions. A model can name a tool it was never shown, and `run_tool` would find `task` in the registry.

**3. Running a child.** `Subagents.run` is the tool's function. It builds the child's tools and system prompt, and calls chapter 9's `agent_loop` with a new, one-message conversation:

```python
        explore = args.agent == "explore"
        allowed = EXPLORE_TOOLS if explore else WORKER_TOOLS
        tools = [tool for tool in TOOLS if tool["function"]["name"] in allowed]
        system = f"{SYSTEM}\n\n{CHILD_LINES[args.agent]}"
        rules = ChildRules(cwd, allowed, read_only=explore, turns=CHILD_TURNS)
        hooks = [rules] + ([] if explore else self.parent_hooks)
        hooks.append(Compactor(self.client, self.profile, system))  # its own window
        messages: list[Message] = [User(text=args.prompt)]  # the fresh context: nothing else
```

A worker gets the parent's `Permissions` object itself, not a copy, so it asks you the same way, and in the middle of the same terminal. An explore child gets no `Permissions` at all: `ChildRules` already says no to everything that would ask.

`agent_loop` gains one argument, `tools`, so the child is sent only its own tool descriptions. Everything else is the loop from chapter 9, unchanged. That is the point of the chapter: a subagent is not a new kind of program. It is the same loop, called again, with less.

**4. The answer.** When the loop returns, the child's last reply is the result, cut if it is long. The child's `messages` list is simply dropped:

```python
        answer = reply.text.strip() or "Error: the agent gave no answer."
        if len(answer) > ANSWER_CHARS:
            answer = answer[:ANSWER_CHARS] + "\n[the rest of the answer was cut off]"
        return answer
```

**5. One more tool.** As with the advisor, two lines. `needs_asking` lets `task` itself through, since each of the child's calls is checked:

```python
def add_subagents(subagents: Subagents) -> None:
    REGISTRY["task"] = (Task, subagents.run)
    TOOLS.append(describe("task", Task))
```

## Try it

Start a model server first ([setup](../README.md#setup)). Then work on a copy of the chapters, which is large enough to search, so the worker in step 4 cannot change your checkout:

```bash
REPO=$PWD                       # run this line in the repository
rm -rf /tmp/sheru-16 && cp -R chapters /tmp/sheru-16 && cd /tmp/sheru-16
uv run --project "$REPO" "$REPO/chapters/16_subagents/agent.py"
```

1. Ask `Use an explore task to find where chapter 13 saves a session, then tell me the function name.` Watch for `[explore starts: …]`: the child's own tool calls follow, then `[explore done]`. After the reply, the agent prints the tasks' tokens apart from its own.
2. Type `/context`. The parent's conversation holds your message, the `task` call and one result, not the files the child read.
3. Ask the same question without the word "task". Does the model use the tool by itself? Compare `/context` afterwards.
4. Ask `Use a worker task to run "touch done.txt".` `touch` is not on chapter 5's read-only list, so the worker asks you, through the parent's permissions. Answer `n`, and see the refusal come back in the child's answer.

## Token cost

Measured with the `o200k_base` tokenizer:

| What | Tokens |
|---|---|
| Every parent request in chapter 15, no advisor | 339 |
| The `task` tool's description, added to every parent request | 140 |
| An explore child's first request: prompt and its two tools | 232, plus the task text |
| A worker child's first request: prompt and four tools | 374, plus the task text |

The parent pays 140 tokens a request for having the tool, whether it is used or not. A task pays the child's fixed prompt once per child request, plus whatever the child reads. In exchange, the parent's conversation grows by the answer only. Whether that trade is worth it depends on how much the child reads. Sheru measured it in [ablation 005](../../evals/ablations/005-subagents.md): on its tasks a local Qwen model called `task` in 1 of 72 attempts, so the tool stays off by default.

On Sheru's own repository, about 24,000 lines of Python, one live run of the production `task` tool with a local Qwen model gave this picture: the explore child made 22 tool calls and used about 112,000 tokens, most of them cached, to find a function and its three callers. The parent used about 3,200 tokens of its own, and its conversation grew by one answer of about 900 tokens.

## Exercises

1. Several explore tasks change nothing, so they could run at once, as several `read` calls do since chapter 8. Let `run_calls` run `task` calls in parallel when every one of them is `explore`. What goes wrong on a local server that answers one request at a time?
2. Save each child's conversation to its own file, `.chapter16-task-N.jsonl`, and print its name with the answer. When an answer looks wrong, can you see from the file where the child went astray?
3. Give the child a different model: a small fast one for `explore`, and the working model for `worker`. Chapter 15's `make_advisor` shows how to make a second client.

## Where this lives in production

[`sheru_coding/subagents.py`](../../packages/sheru-coding/src/sheru_coding/subagents.py) has `Subagents`, the `task` tool and `ReadOnly`, with the same rules: one level, explore refused rather than asking, 50 turns, about 2,000 tokens of answer, and children's usage counted apart.

Production adds what the exercises suggest. Explore tasks run in parallel up to the model's `max_parallel_requests`, which is 1 for local servers; workers run one at a time, since they share the folder. Explore's check is stricter than this chapter's: a call must pass both the strict read-only list and the guarded one from [spec 04](../../docs/specs/04-coding.md#permissions), so a child cannot read `.env` either. Each child's conversation is saved as its own session, linked to the parent's: `sheru sessions show` names it, `sheru -c` never continues it, and deleting the parent deletes it.

In a chat, a task's steps show as dim lines under it, and the footer adds what tasks used. It is off by default: start with `sheru --subagents`, set `subagents = true` in `~/.config/sheru/config.toml`, or type `/subagents on` in a chat. In `--json` mode, the result's `usage` includes the children's tokens, and a `subagents` key gives them apart, so evals count what a task really cost.

Next: MCP, in chapter 17. Tools from other programs, without paying for every tool on every request.
