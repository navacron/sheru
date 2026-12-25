import asyncio
import time


async def test_the_loop_works_with_an_async_client(agent, afake, call, tmp_path):
    (tmp_path / "a.txt").write_text("hello")
    client = afake([call("read", path="a.txt")], "It says hello.")
    messages = [agent.User(text="read a.txt")]
    reply = await agent.agent_loop(client, "m", messages, tmp_path, [])
    assert reply.text == "It says hello."
    assert messages[2] == agent.ToolResult(call_id="call_1_0", text="hello")


async def test_reads_run_at_the_same_time(agent, afake, call, tmp_path, monkeypatch):
    started, both = [], asyncio.Event()

    async def slow_read(args, cwd):
        started.append(args.path)
        if len(started) == 2:
            both.set()
        await asyncio.wait_for(both.wait(), 2)  # times out unless the other read has started
        return f"read {args.path}"

    monkeypatch.setitem(agent.REGISTRY, "read", (agent.Read, slow_read))
    client = afake([call("read", path="a"), call("read", path="b")], "done")
    messages = [agent.User(text="read both")]
    await agent.agent_loop(client, "m", messages, tmp_path, [])
    assert [m.text for m in messages[2:4]] == ["read a", "read b"]  # results stay in call order


async def test_a_call_that_changes_things_makes_them_run_in_order(agent, afake, call, tmp_path):
    client = afake([call("write", path="a.txt", content="new"), call("read", path="a.txt")], "done")
    messages = [agent.User(text="write then read")]
    await agent.agent_loop(client, "m", messages, tmp_path, [])
    assert messages[3].text == "new"  # the read ran after the write


async def test_cancelling_stops_the_command_and_keeps_the_conversation_valid(
    agent, afake, call, tmp_path
):
    client = afake([call("bash", command="sleep 30; touch late.txt")])
    messages = [agent.User(text="wait")]
    work = asyncio.create_task(agent.agent_loop(client, "m", messages, tmp_path, []))
    await asyncio.sleep(0.5)  # the command is running now
    started = time.monotonic()
    work.cancel()
    try:
        await work
    except asyncio.CancelledError:
        pass
    assert time.monotonic() - started < 5
    assert isinstance(messages[1], agent.Assistant)
    assert messages[2] == agent.ToolResult(
        call_id="call_1_0", text="Error: cancelled before it finished"
    )
    await asyncio.sleep(0.1)
    assert not (tmp_path / "late.txt").exists()


async def test_commands_that_take_too_long_are_stopped(agent, tmp_path, monkeypatch):
    real = asyncio.wait_for
    monkeypatch.setattr(agent.asyncio, "wait_for", lambda work, timeout: real(work, 0.2))
    output = await agent.run_tool("bash", '{"command": "sleep 5"}', tmp_path, [])
    assert output.startswith("Error: TimeoutError")


async def test_hooks_are_awaited(agent, afake, call, tmp_path):
    permissions = agent.Permissions(tmp_path, ask=lambda question: "n")
    client = afake([call("bash", command="touch made.txt")], "ok")
    messages = [agent.User(text="make it")]
    await agent.agent_loop(client, "m", messages, tmp_path, [permissions])
    assert messages[2].text == "Error: not run. The user said no"
    assert not (tmp_path / "made.txt").exists()
