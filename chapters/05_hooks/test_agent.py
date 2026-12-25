import pytest


@pytest.mark.parametrize(
    ("command", "asks"),
    [
        ("ls -la", False),
        ("grep -n foo notes.txt", False),
        ("cat ../secret.txt", True),
        ("cat /etc/passwd", True),
        ("cat ~/.ssh/id_rsa", True),
        ("rm notes.txt", True),
        ("echo hi > notes.txt", True),
        ("ls | sh", True),
        ("echo $(whoami)", True),
        ("cat 'unclosed", True),
    ],
)
def test_which_commands_ask(agent, tmp_path, command, asks):
    assert (agent.needs_asking(tmp_path, "bash", agent.Bash(command=command)) is not None) == asks


def test_paths_through_symlinks_are_checked(agent, tmp_path):
    (tmp_path / "escape").symlink_to("/etc")
    assert agent.needs_asking(tmp_path, "read", agent.Read(path="escape/hosts"))
    assert agent.needs_asking(tmp_path, "write", agent.Write(path="new.txt", content="")) is None


def test_a_refused_call_does_not_run(agent, fake, call, tmp_path):
    asked = []
    permissions = agent.Permissions(tmp_path, ask=lambda q: asked.append(q) or "n")
    client = fake([call("bash", command="touch made.txt")], "ok")
    messages = []
    agent.agent_loop(client, "m", messages, tmp_path, [permissions])
    assert len(asked) == 1 and "not on the read-only list" in asked[0]
    assert messages[1]["content"] == "Error: not run. The user said no"
    assert not (tmp_path / "made.txt").exists()


def test_an_approved_call_runs(agent, fake, call, tmp_path):
    permissions = agent.Permissions(tmp_path, ask=lambda q: "y")
    client = fake([call("bash", command="touch made.txt")], "ok")
    agent.agent_loop(client, "m", [], tmp_path, [permissions])
    assert (tmp_path / "made.txt").exists()


def test_safe_calls_do_not_ask(agent, fake, call, tmp_path):
    permissions = agent.Permissions(tmp_path, ask=lambda q: pytest.fail(f"asked: {q}"))
    client = fake(
        [call("write", path="a.txt", content="x"), call("bash", command="cat a.txt")], "ok"
    )
    messages = []
    agent.agent_loop(client, "m", messages, tmp_path, [permissions])
    assert messages[2]["content"].startswith("x")


def test_output_cap_keeps_the_end(agent, fake, call, tmp_path):
    client = fake([call("bash", command="seq 1 5000")], "ok")
    messages = []
    agent.agent_loop(client, "m", messages, tmp_path, [agent.OutputCap(max_chars=100)])
    output = messages[1]["content"]
    assert output.startswith("[First") and output.endswith("(exit code 0)")
    assert len(output) < 150


def test_first_refusal_wins(agent, tmp_path):
    class No(agent.Hooks):
        def before_tool(self, name, args):
            return "first"

    class Never(agent.Hooks):
        def before_tool(self, name, args):
            pytest.fail("a later hook was asked")

    assert agent.run_tool("bash", '{"command": "ls"}', tmp_path, [No(), Never()]) == (
        "Error: not run. first"
    )


def test_no_answer_means_no(agent, tmp_path):
    def closed(question):
        raise EOFError

    refusal = agent.Permissions(tmp_path, ask=closed).before_tool(
        "bash", agent.Bash(command="rm x")
    )
    assert refusal == "The user said no"
