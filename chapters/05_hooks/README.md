# 5. Hooks and permissions

## Problem

The agents in chapters 1 to 4 run whatever the model writes. That is why they work in an empty temporary folder. To work on a real project, the agent has to stop before risky actions and ask you.

The obvious fix is an `if` inside the loop: "if the command looks dangerous, ask". Then output limits need another `if`, and logging another. Soon the loop is mostly features, and none of them can be removed.

## Idea

Leave the loop alone. Give it fixed points where other code can step in, called hooks. The loop calls every hook at each point, without knowing what any of them is for.

![before_tool hooks may refuse, the tool runs, then after_tool hooks may shorten the result](images/hooks.svg)

A feature is a class that overrides the hooks it needs. To remove a feature, leave it out of the list.

This chapter builds on chapter 2's four tools. Streaming (chapter 3) and the provider adapters (chapter 4) are left out, so the new part stays easy to see.

## Code

**1. `Hooks` does nothing.** Both methods return "carry on": `before_tool` returns `None`, and `after_tool` returns the output unchanged.

```python
class Hooks:
    def before_tool(self, name: str, args: BaseModel) -> str | None:
        return None

    def after_tool(self, name: str, args: BaseModel, output: str) -> str:
        return output
```

**2. `run_tool` calls them in order.** The first refusal wins, and becomes an error result like any other. The model reads `Error: not run. The user said no` and can choose something else.

**3. Permissions allow what is clearly safe.** Reading and writing inside the project are allowed. So are commands on a short read-only list, such as `ls`, `cat` and `grep`, as long as every path stays inside the project. Everything else asks.

The list is deliberately small, and the checks fail towards asking:

- **Paths are resolved before checking.** `..` and symlinks are followed, so `escape/hosts` is caught when `escape` links to `/etc`.
- **Shell features always ask.** `>`, `|`, `;`, `$(...)` and backticks can turn a harmless command into a harmful one. `cat x > notes.txt` starts with `cat`, but it overwrites a file.
- **A command that cannot be parsed asks.**

**4. The question is a function.** `Permissions` takes `ask`, which is `input` by default. Tests pass a function that answers for them.

**5. The output cap keeps the end.** For commands, errors and exit codes come last, so `OutputCap` cuts from the start. Chapter 2 cut output inside `bash`. Now it is a separate feature that can be measured and changed by itself.

> **This is a guardrail, not a sandbox.** If you approve `pytest`, it runs whatever the project's tests contain, with all your permissions. For code you do not trust, use a container.

## Try it

Start a model server first ([setup](../README.md#setup)). This agent works in the folder you start it from, so start it in a scratch folder:

```bash
REPO=$PWD                       # run this line in the repository
mkdir -p /tmp/sheru-5 && cd /tmp/sheru-5
uv run --project "$REPO" "$REPO/chapters/05_hooks/agent.py"
```

`--project` tells uv where the dependencies are, without changing the folder the agent works in.

1. `Create hello.py that prints the first 10 squares, then run it.` Writing does not ask. Running `python hello.py` does.
2. `What files are here?` `ls` runs without asking.
3. `Show me /etc/hosts.` Say no, and watch how the model responds to the refusal.

## Token cost

339 tokens per request, the same as chapter 2. Hooks change what happens around the model, not what it is sent.

## Exercises

1. Add "always" to the question, so that approving the same command again is not needed.
2. Write a hook that logs every call and its output to a file. Did you need to change `agent_loop`?
3. Add `git status` and `git diff` to the read-only list. Which `git` options would make them unsafe?
4. Turn the policy around: allow every command, and ask only when its first word is `rm`, `sudo` or `pip`. Then try `ls; rm x`, `cd src && rm x` and `bash -c 'rm x'`. Why does the check have to look at every part of a command? Compare your answer with [`guard.py`](../../packages/sheru-coding/src/sheru_coding/guard.py).

## Where this lives in production

[`sheru_agent/hooks.py`](../../packages/sheru-agent/src/sheru_agent/hooks.py) has three more hook points: before each request (for compaction), on context overflow, and for messages typed while the agent works.

[`sheru_coding/permissions.py`](../../packages/sheru-coding/src/sheru_coding/permissions.py) is the full version. It allows `|` and `&&` when every part is read-only. It knows the options that make safe commands unsafe, such as `rg --pre` or `find -exec`. It protects `.git/` and `.sheru/`, remembers "always" for a session, and shows one question at a time when tools run in parallel. When no one can answer, as in `sheru -p`, it denies. Its rules are checked by a table of over 60 cases in [`test_permissions.py`](../../packages/sheru-coding/tests/test_permissions.py).

That strict policy is the one this chapter builds, and Sheru keeps it as `permissions = "ask"`. It is not the default. On real tasks almost every command is a test run, a build or a script, so it asked about nearly everything, and people learn to say yes without reading. Sheru's default, "guarded" ([`guard.py`](../../packages/sheru-coding/src/sheru_coding/guard.py)), turns the list around: commands run unless some part deletes, installs packages, reaches the network, needs `sudo`, publishes or throws away git work, or touches files outside the project or ones that hold secrets. It is the same hook with a different `decide`. Pi, for comparison, has no permission checks at all and recommends a container instead.

[`sheru_coding/output.py`](../../packages/sheru-coding/src/sheru_coding/output.py) is the output cap. Chapter 11 replaces it with a context budget.

Next: [Typed messages](../06_types/README.md)
