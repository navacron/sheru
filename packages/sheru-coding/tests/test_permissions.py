"""Permission decisions, from the table in docs/specs/04-coding.md."""

import asyncio
from pathlib import Path

import pytest
from sheru_ai import ToolCall
from sheru_coding import ApprovalReply, Permissions, check_command, check_path
from sheru_coding.permissions import remember_keys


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
    assert reason and "No one can approve" in reason


async def test_yolo_allows_everything(project):
    assert (
        await Permissions(project, None, yolo=True).before_tool(call("bash", command="rm x"), None)
        is None
    )


async def test_unknown_tools_ask(project):
    assert await Permissions(project, None).before_tool(call("docs__search", q="x"), None)


@pytest.mark.parametrize("mode", ["ask", "guarded"])
async def test_mcp_finds_tools_freely_and_asks_to_call_one(project, mode):
    hook = Permissions(project, None, mode=mode)
    assert await hook.before_tool(call("mcp", action="search", query="weather"), None) is None
    assert (
        await hook.before_tool(call("mcp", action="describe", server="w", tool="t"), None) is None
    )
    denied = await hook.before_tool(call("mcp", action="call", server="w", tool="t"), None)
    assert denied and "Denied" in denied


async def test_always_for_an_mcp_tool_covers_only_that_tool(project):
    asked: list[str] = []
    hook = Permissions(project, asking_approver(asked))
    first = call("mcp", action="call", server="w", tool="forecast", arguments={"city": "Oslo"})
    again = call("mcp", action="call", server="w", tool="forecast", arguments={"city": "Rome"})
    other = call("mcp", action="call", server="w", tool="delete_city", arguments={})
    for each in (first, again, other):
        assert await hook.before_tool(each, None) is None
    assert len(asked) == 2  # forecast once, then delete_city: always was for forecast only


def asking_approver(asked: list[str]):
    async def approver(request):
        asked.append(request.summary)
        return ApprovalReply(allow=True, remember_for_session=True)

    return approver


async def test_always_covers_the_program_inside_the_project(project):
    asked: list[str] = []
    hook = Permissions(project, asking_approver(asked), mode="ask")
    for command in [
        "python -m pytest -q",
        "python -m pytest -x tests/test_app.py",
        "python -m pytest -q 2>&1 | tail -20",
        "cd src && python -m pytest",  # cd asks once, on its own
        "cd src && python -m pytest -q",
        "python -m pytest /etc",  # a path outside the project asks
        "git add src/app.py",
        "git commit -m 'Fix the bug'",  # another subcommand asks
        "git add .",
    ]:
        assert await hook.before_tool(call("bash", command=command), None) is None
    assert asked == [
        "python -m pytest -q",
        "cd src && python -m pytest",
        "python -m pytest /etc",
        "git add src/app.py",
        "git commit -m 'Fix the bug'",
    ]


@pytest.mark.parametrize(
    ("command", "keys"),
    [
        ("pytest -x", ["bash:pytest"]),
        ("uv run pytest -q", ["bash:uv run pytest"]),
        ("uv run python -m pytest", ["bash:uv run python -m pytest"]),
        ("python run.py --fast", ["bash:python run.py"]),
        ("npm test", ["bash:npm test"]),
        ("ls && make build", ["bash:make"]),
        ("python -c 'print(1)'", None),  # runs anything
        ("uv run python -c 'print(1)'", None),
        ("bash -c 'rm -rf x'", None),
        ("sudo make install", None),
        ("xargs rm", None),
        ("FOO=1 pytest", None),
        ("rm escape/passwd", None),  # a symlink out of the project
        ("rm ../other", None),
        ("pytest > out.txt", None),  # a real redirection
        ("git -C /tmp status", None),
    ],
)
def test_what_always_remembers(project, command, keys):
    assert remember_keys(project, command, "ask") == keys


async def test_a_command_that_cannot_widen_is_remembered_exactly(project):
    asked: list[str] = []
    hook = Permissions(project, asking_approver(asked), mode="ask")
    for command in ["python -c 'print(1)'", "python -c 'print(1)'", "python -c 'print(2)'"]:
        assert await hook.before_tool(call("bash", command=command), None) is None
    assert asked == ["python -c 'print(1)'", "python -c 'print(2)'"]


async def test_always_for_an_mcp_tool_covers_the_tool(project):
    asked: list[str] = []
    hook = Permissions(project, asking_approver(asked), mode="ask")
    for query in ["a", "b"]:
        assert await hook.before_tool(call("search", query=query), None) is None
    assert len(asked) == 1


async def test_always_for_a_protected_write_covers_that_file_only(project):
    asked: list[str] = []
    hook = Permissions(project, asking_approver(asked), mode="ask")
    for path in [".git/hooks/pre-commit", ".git/hooks/pre-commit", ".git/config"]:
        assert await hook.before_tool(call("write", path=path, content=""), None) is None
    assert asked == ["write .git/hooks/pre-commit", "write .git/config"]


def test_harmless_redirections_do_not_ask(project):
    assert check_command(project, "ls 2>/dev/null")[0] == "allow"
    assert check_command(project, "git status 2>&1 | head")[0] == "allow"
    assert check_command(project, "cat x 2>&1>out")[0] == "ask"
    assert check_command(project, "ls >/dev/null2")[0] == "ask"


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

    hook = Permissions(project, approver, mode="ask")
    await asyncio.gather(
        *(hook.before_tool(call("read", path=f"/etc/{n}"), None) for n in range(5))
    )
    assert most == 1
