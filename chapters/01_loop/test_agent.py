def test_runs_commands_until_the_model_stops_asking(agent, fake, call, tmp_path):
    client = fake(
        [call("bash", command="echo hello > a.txt")],
        [call("bash", command="cat a.txt"), call("bash", command="exit 3")],
        "It says hello.",
    )
    messages = [{"role": "user", "content": "go"}]
    assert agent.agent_loop(client, "m", messages, str(tmp_path)) == "It says hello."
    assert [m["role"] for m in messages] == [
        "user", "assistant", "tool", "assistant", "tool", "tool", "assistant",
    ]  # fmt: skip
    assert "hello" in messages[4]["content"]
    assert "exit code 3" in messages[5]["content"]
    assert messages[4]["tool_call_id"] == messages[3]["tool_calls"][0]["id"]


def test_bad_arguments_go_back_to_the_model(agent, fake, tmp_path):
    client = fake(
        [{"name": "bash", "arguments": "{oops"}], [{"name": "bash", "arguments": "{}"}], "ok"
    )
    messages = []
    assert agent.agent_loop(client, "m", messages, str(tmp_path)) == "ok"
    assert all("invalid arguments" in m["content"] for m in messages if m["role"] == "tool")
