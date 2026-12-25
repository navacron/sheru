"""Permission decisions, from the table in docs/specs/04-coding.md."""

import asyncio
from pathlib import Path

import pytest
from sheru_ai import ToolCall
from sheru_coding import ApprovalReply, Permissions, check_command, check_path


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "src").mkdir()
    (tmp_path / "src/app.py").write_text("")
    (tmp_path / "escape").symlink_to("/etc")
    (tmp_path / "passwd").symlink_to("/etc/passwd")
    (tmp_path / "alias.py").symlink_to(tmp_path / "src/app.py")
    return tmp_path


COMMANDS = [
    # Read-only commands inside the project
    ("ls", "allow"),
    ("ls -la src", "allow"),
    ("pwd", "allow"),
    ("cat src/app.py", "allow"),
    ("head -n 20 src/app.py", "allow"),
    ("tail -5 src/app.py", "allow"),
    ("wc -l src/app.py", "allow"),
    ("rg TODO", "allow"),
    ("rg -n 'def main' src", "allow"),
    ("grep -rn foo .", "allow"),
    ("find . -name '*.py'", "allow"),
    ("git status", "allow"),
    ("git log --oneline -5", "allow"),
    ("git diff HEAD~1", "allow"),
    ("git show HEAD:src/app.py", "allow"),
    ("cat src/app.py | wc -l", "allow"),
    ("rg foo | head -5", "allow"),
    ("ls && git status", "allow"),
    ("cat alias.py", "allow"),
    ("echo hello", "allow"),
    ("sort src/app.py", "allow"),
    ("cat ./src/../src/app.py", "allow"),
    # Paths outside the project
    ("cat /etc/passwd", "ask"),
    ("ls /", "ask"),
    ("ls ~", "ask"),
    ("cat ~/.ssh/id_rsa", "ask"),
    ("cat ../secret", "ask"),
    ("ls ..", "ask"),
    ("cat src/../../x", "ask"),
    ("cat escape/hosts", "ask"),
    ("cat passwd", "ask"),
    ("grep --file=/etc/passwd x", "ask"),
    ("find / -name x", "ask"),
    ("rg foo /", "ask"),
    # Commands that write or run things
    ("rm -rf src", "ask"),
    ("python script.py", "ask"),
    ("pytest", "ask"),
    ("touch x", "ask"),
    ("git commit -m x", "ask"),
    ("git push", "ask"),
    ("git checkout main", "ask"),
    ("git branch -D main", "ask"),
    ("git", "ask"),
    ("cat x | sh", "ask"),
    ("ls || rm x", "ask"),
    ("ls; rm x", "ask"),
    ("sudo ls", "ask"),
    ("env ls", "ask"),
    # Shell features
    ("echo hi > out.txt", "ask"),
    ("cat < src/app.py", "ask"),
    ("echo $(rm x)", "ask"),
    ("echo `rm x`", "ask"),
    ("echo $HOME", "ask"),
    ("sleep 10 &", "ask"),
    ("(ls)", "ask"),
    ("ls\nrm x", "ask"),
    ("{ ls; }", "ask"),
    # Known unsafe options
    ("rg --pre cat foo", "ask"),
    ("rg --pre=./x foo", "ask"),
    ("find . -exec rm {} +", "ask"),
    ("find . -delete", "ask"),
    ("find . -fprint out", "ask"),
    ("git diff --output=x", "ask"),
    ("git log --ext-diff", "ask"),
    ("git -c core.pager=sh log", "ask"),
    ("git -C /tmp status", "ask"),
    ("sort -o out src/app.py", "ask"),
    # Cannot be parsed
    ("cat 'unclosed", "ask"),
    ("ls |", "ask"),
    ("", "ask"),
]


@pytest.mark.parametrize("command, expected", COMMANDS)
def test_commands(project, command, expected):
    assert check_command(project, command)[0] == expected


PATHS = [
    ("src/app.py", False, "allow"),
    ("src/app.py", True, "allow"),
    ("new/file.txt", True, "allow"),
    (".gitignore", True, "allow"),
    (".git/config", False, "allow"),
    (".git/hooks/pre-commit", True, "ask"),
    (".sheru/config.toml", True, "ask"),
    ("/etc/passwd", False, "ask"),
    ("../x", True, "ask"),
    ("~/.bashrc", True, "ask"),
    ("escape/hosts", False, "ask"),
    ("passwd", True, "ask"),
    ("alias.py", True, "allow"),
]


@pytest.mark.parametrize("path, writing, expected", PATHS)
def test_paths(project, path, writing, expected):
    assert check_path(project, path, writing)[0] == expected


def test_table_is_large_enough():
    assert len(COMMANDS) + len(PATHS) >= 60


def call(name: str, **args) -> ToolCall:
    return ToolCall(id=name, name=name, arguments=args)


async def test_no_approver_means_deny(project):
    hook = Permissions(project, None)
    assert await hook.before_tool(call("bash", command="ls"), None) is None
    reason = await hook.before_tool(call("bash", command="rm x"), None)
    assert reason and "no one is available" in reason


async def test_yolo_allows_everything(project):
    assert (
        await Permissions(project, None, yolo=True).before_tool(call("bash", command="rm x"), None)
        is None
    )


async def test_unknown_tools_ask(project):
    assert await Permissions(project, None).before_tool(call("mcp", server="x"), None)


async def test_always_covers_only_the_same_command(project):
    asked = []

    async def approver(request):
        asked.append(request.summary)
        return ApprovalReply(allow=True, remember_for_session=True)

    hook = Permissions(project, approver)
    for command in ["pytest", "pytest", "pytest -x"]:
        assert await hook.before_tool(call("bash", command=command), None) is None
    assert asked == ["pytest", "pytest -x"]


async def test_denial_is_reported_to_the_model(project):
    async def approver(request):
        return ApprovalReply(allow=False)

    reason = await Permissions(project, approver).before_tool(call("bash", command="rm x"), None)
    assert reason and "denied" in reason


async def test_prompts_appear_one_at_a_time(project):
    open_prompts = 0
    most = 0

    async def approver(request):
        nonlocal open_prompts, most
        open_prompts += 1
        most = max(most, open_prompts)
        await asyncio.sleep(0.01)
        open_prompts -= 1
        return ApprovalReply(allow=True)

    hook = Permissions(project, approver)
    await asyncio.gather(
        *(hook.before_tool(call("read", path=f"/etc/{n}"), None) for n in range(5))
    )
    assert most == 1
