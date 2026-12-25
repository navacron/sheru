# 8. Async

## Problem

The agent in chapter 7 does one thing at a time, and nothing can interrupt it:

- **Calls wait for each other.** When the model asks to read five files in one reply, they are read one after another. For files that is quick, but the same holds for anything slow: web pages, other agents, MCP servers.
- **Ctrl+C kills everything.** You started a test run that will take ten minutes, and you see it is the wrong one. Ctrl+C stops the whole program. Worse, if it stops between a tool call and its result, the saved conversation has a call with no answer, and the next request fails. That was [chapter 6](../06_types/README.md)'s second exercise.

## Idea

Write the loop with `async`, so one program can wait for several things at once, and can stop one of them cleanly.

![The model asks for three reads; they run at the same time and their results are added in call order. A write makes calls run one by one. Ctrl+C cancels the work, and every call still gets a result](images/async.svg)

## Async in five minutes

If you have not used `async` before, this is all the chapter needs.

**A normal function runs to the end.** While `subprocess.run("pytest")` waits, your program can do nothing else.

**An `async def` function can pause.** Calling it does not run it. It gives a *coroutine*, a paused piece of work. `await` runs it, and wherever it waits, for the network or a process, Python can run other work meanwhile. Only one piece of Python runs at any moment. The waiting is what overlaps.

```python
async def read_two():
    a = await fetch("a")      # waits here; other work may run meanwhile
    b = await fetch("b")      # starts only after a is done
    return a, b
```

**`asyncio.run(main())` starts it all.** It runs the event loop, the scheduler that decides what runs next, until `main` finishes. Only `async def` functions can use `await`, so async spreads upwards: if `bash` awaits, `run_tool` must be async, and so must the loop.

**A task is work started in the background.** `asyncio.create_task(work())` starts `work` and returns at once. A `TaskGroup` starts several and waits for all of them:

```python
async with asyncio.TaskGroup() as group:
    group.create_task(fetch("a"))
    group.create_task(fetch("b"))
# here both are finished; if one failed, the other was cancelled
```

**Cancelling raises an error inside the work.** `task.cancel()` makes the `await` the task is paused on raise `asyncio.CancelledError`. It travels up like any error, so `try`/`finally` blocks run on the way out. That is how cleanup happens.

**`async with` and `async for`** are the same as `with` and `for`, for things that need to wait: opening and closing a connection, or the next chunk of a stream.

## Code

**1. The tools become `async def`.** `read`, `write` and `edit` only gain the word. `bash` changes most: `asyncio.create_subprocess_shell` starts the command without waiting for it. `start_new_session=True` puts the command in a process group of its own, so the `finally` block can kill it and anything it started, when it times out or is cancelled.

**2. The hooks are awaited.** `Hooks` methods are `async def`, so a hook can wait for something too. `Permissions` still calls `input()`, which pauses everything until you answer. While it waits for you nothing else can happen, and two calls cannot ask at once. The cost is that Ctrl+C only takes effect after you answer.

**3. `ask` reads the stream with `async for`, inside `async with`.** The `async with` makes sure the connection is closed even if the request is cancelled part way.

**4. `run_calls` runs reads together.** If every call in the reply is a `read`, they run as tasks in a `TaskGroup`. If any can change something, they run one by one in order, because `write` then `read` must read the new file. Either way the results are added in the order of the calls.

**5. The `finally` block answers every call.** `outputs` starts with "cancelled" for every call, and each finished call replaces its own. The `finally` adds a result for each call however the block ends: finished, failed, or cancelled. The conversation stays valid, and the saved file too.

**6. Ctrl+C cancels the work, not the program.** `main` runs each request as a task and, while it runs, sets Ctrl+C to call `work.cancel()`. Afterwards it restores Ctrl+C, so that at the prompt it quits as before.

**7. If cancelled while the model is answering, nothing is added.** The reply was not finished, so there is nothing valid to save. Your message is kept, and you can ask again.

## Try it

Start a model server first ([setup](../README.md#setup)). This agent works in the folder you start it from:

```bash
REPO=$PWD                       # run this line in the repository
mkdir -p /tmp/sheru-8 && cd /tmp/sheru-8 && touch a.txt b.txt c.txt
uv run --project "$REPO" "$REPO/chapters/08_async/agent.py"
```

1. `Read a.txt, b.txt and c.txt.` If the model sends the three calls in one reply, all three lines appear before any result is used.
2. `Run "sleep 60 && echo done".` Approve it, then press Ctrl+C. The command stops at once, and you are back at the prompt. Ask `What happened to the command?` The model knows it was cancelled.
3. Quit, start again, and ask a question. The saved conversation loads and works, even though you stopped it part way.

## Token cost

339 tokens per request, as in chapter 7. Async changes when work happens, not what is sent.

## Exercises

1. Add a `sleep` to `read` and time step 1 with and without the `TaskGroup`.
2. Let `bash` run in parallel too, when chapter 5's `needs_asking` finds the command read-only. What could go wrong if two parallel commands needed asking?
3. Make Ctrl+C during a `bash` command stop only that command, and let the model continue. Where does the `CancelledError` need to be caught?

## Where this lives in production

[`sheru_agent/loop.py`](../../packages/sheru-agent/src/sheru_agent/loop.py) is this design, with events and hooks from chapters 3 and 5:

- **`_run_tools`** has the same `outputs` list, `TaskGroup` and `finally`. Which calls may run together is up to each tool: `Tool.is_sequential(args)` in [`tools.py`](../../packages/sheru-agent/src/sheru_agent/tools.py). `read` says no in [`files.py`](../../packages/sheru-coding/src/sheru_coding/files.py), with `sequential=False`, and everything else says yes.
- **`run_agent`** catches `CancelledError`, reports `AgentEnd(reason="cancelled")`, and raises it again, so the caller still sees the cancel.
- **`emit` is async**, so a listener may wait, for example to write a line to a file.
- **`_stream_reply`** uses `aclosing`, the `async with` for generators, so a provider's stream is always closed.

[`sheru_coding/shell.py`](../../packages/sheru-coding/src/sheru_coding/shell.py) streams a command's output as it comes, with `on_update`, and kills the process group in a `finally`, as here.

In [`sheru_cli/main.py`](../../packages/sheru-cli/src/sheru_cli/main.py), each message runs with `asyncio.Runner`, which turns Ctrl+C into a cancel of the running task, as `add_signal_handler` does here. Approval goes through an `Approver`, an async function that [`permissions.py`](../../packages/sheru-coding/src/sheru_coding/permissions.py) awaits while holding an `asyncio.Lock`, so parallel calls ask one at a time. The CLI's approver is `ChatDisplay.approve` in [`render.py`](../../packages/sheru-cli/src/sheru_cli/render.py).

Next: [Know your model](../09_models/README.md)
