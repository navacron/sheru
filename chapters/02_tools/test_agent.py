import json

import pytest


def test_write_edit_read_bash(agent, fake, call, tmp_path):
    client = fake(
        [call("write", path="src/a.py", content="x = 1\ny = 2\n")],
        [call("edit", path="src/a.py", old="x = 1", new="x = 10")],
        [call("read", path="src/a.py"), call("bash", command="grep -c y src/a.py")],
        "done",
    )
    messages = []
    assert agent.agent_loop(client, "m", messages, tmp_path) == "done"
    results = [m["content"] for m in messages if m["role"] == "tool"]
    assert results[2] == "x = 10\ny = 2"
    assert results[3].startswith("1\n")


@pytest.mark.parametrize(
    ("name", "arguments", "expected"),
    [
        ("fly", {}, "no tool named fly"),
        ("read", {}, "path: Field required"),
        ("read", {"path": "missing"}, "FileNotFoundError"),
        ("edit", {"path": "f", "old": "a", "new": "b"}, "matches 2 places"),
        ("edit", {"path": "f", "old": "z", "new": "b"}, "matches 0 places"),
    ],
)
def test_errors_are_results(agent, tmp_path, name, arguments, expected):
    (tmp_path / "f").write_text("a a")
    result = agent.run_tool(name, json.dumps(arguments), tmp_path)
    assert result.startswith("Error:")
    assert expected in result
    assert (tmp_path / "f").read_text() == "a a"


def test_long_files_say_how_to_continue(agent, tmp_path):
    (tmp_path / "f").write_text("\n".join(str(i) for i in range(1, 601)))
    first = agent.run_tool("read", '{"path": "f"}', tmp_path)
    assert "100 more lines. Continue with offset=501" in first
    second = agent.run_tool("read", '{"path": "f", "offset": 501}', tmp_path)
    assert second.splitlines()[0] == "501"
    assert "more lines" not in second
