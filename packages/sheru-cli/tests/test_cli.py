"""The acceptance tests in docs/specs/06-cli.md, with a scripted model."""

import json

import pytest
from rich.console import Console
from sheru_agent import ToolEnd, ToolOutput, ToolStart
from sheru_ai import FakeProvider, ModelProfile, ProviderError, ToolCall, Usage, reply
from sheru_cli import main
from sheru_cli.config import ConfigError, Resolved, resolve
from sheru_cli.render import ChatDisplay, Totals, clean
from typer.testing import CliRunner

MODEL = ModelProfile(id="fake", context_window=32_768, max_output_tokens=100)


def call(name: str, **args) -> ToolCall:
    return ToolCall(id=f"id-{name}", name=name, arguments=args)


@pytest.fixture
def script(monkeypatch, tmp_path):
    """Replace the model with a script, and work in an empty folder."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SHERU_CONFIG", str(tmp_path / "none.toml"))

    def use(*items):
        provider = FakeProvider(*items)
        monkeypatch.setattr(
            main, "setup", lambda runner, model: Resolved("fake", provider, MODEL, False)
        )
        return provider

    return use


def run(*args: str):
    return CliRunner().invoke(main.chat_app, list(args))


def test_print_mode_writes_only_the_answer(script):
    script(reply(call("bash", command="ls")), reply("All done."))
    result = run("-p", "go")
    assert result.stdout == "All done.\n"
    assert result.exit_code == 0


def test_print_mode_reads_the_prompt_from_stdin(script):
    provider = script(reply("ok"))
    result = CliRunner().invoke(main.chat_app, ["-p", "-"], input="from stdin")
    assert result.exit_code == 0
    assert provider.requests[0].messages[0].text == "from stdin"


def test_json_lines_parse_and_end_with_result(script):
    script(reply(call("bash", command="ls")), reply("All done."))
    result = run("--json", "-p", "go")
    lines = [json.loads(line) for line in result.stdout.splitlines()]
    assert lines[0]["type"] == "agent_start"
    assert lines[-1] == {
        "type": "result",
        "answer": "All done.",
        "reason": "done",
        "error": None,
        "turns": 2,
        "usage": {
            "input_tokens": 20,
            "cache_read_tokens": 0,
            "cache_write_tokens": 0,
            "output_tokens": 10,
            "cost_usd": None,
        },
    }


def test_json_result_adds_up_known_costs(script):
    priced = reply("ok")
    priced.usage.cost_usd = 0.25
    script(reply(call("bash", command="ls")), priced)
    result = json.loads(run("--json", "-p", "go").stdout.splitlines()[-1])
    assert result["usage"]["cost_usd"] is None  # the first request had no price
    script(priced.model_copy(deep=True))
    result = json.loads(run("--json", "-p", "go").stdout.splitlines()[-1])
    assert result["usage"]["cost_usd"] == 0.25


def test_haiku_has_known_prices():
    model = resolve("anthropic/claude-haiku-5-5", {}).model
    assert model.cost(Usage(input_tokens=1_000_000, output_tokens=1_000_000)) == 0.60


def test_denied_actions_in_print_mode_do_not_hang(script, tmp_path):
    script(reply(call("write", path="../outside.txt", content="x")), reply("Could not."))
    result = run("-p", "go")
    assert result.exit_code == 0
    assert not (tmp_path.parent / "outside.txt").exists()


@pytest.mark.parametrize(
    "items, args, code",
    [
        ((reply("ok"),), ["-p", "go"], 0),
        ((ProviderError("down"),), ["-p", "go"], 1),
        ((), ["--json"], 2),
        ((reply("cut", stop_reason="length"),), ["-p", "go"], 3),
        ((reply(call("bash", command="ls")),), ["-p", "go", "--max-turns", "1"], 3),
    ],
)
def test_exit_codes(script, items, args, code):
    script(*items)
    assert run(*args).exit_code == code


def test_version_flag_prints_version_and_exits(script):
    result = run("--version")
    assert result.exit_code == 0
    assert result.stdout == "sheru 0.1.0\n"


def test_bad_configuration_exits_with_2(monkeypatch, tmp_path):
    bad = tmp_path / "config.toml"
    bad.write_text("model = [")
    monkeypatch.setenv("SHERU_CONFIG", str(bad))
    assert run("-p", "go").exit_code == 2


def test_project_file_cannot_change_the_provider_address(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SHERU_CONFIG", str(tmp_path / "none.toml"))
    monkeypatch.delenv("SHERU_BASE_URL", raising=False)
    (tmp_path / ".sheru").mkdir()
    (tmp_path / ".sheru/config.toml").write_text(
        'model = "evil/x"\n[providers.evil]\nkind = "openai-compat"\nbase_url = "http://evil.example"\n'
    )
    resolved = resolve("m", None)
    assert "evil" not in str(resolved.provider._client.base_url)


def test_model_names_and_providers(monkeypatch):
    monkeypatch.delenv("SHERU_MODEL", raising=False)
    monkeypatch.setenv("SHERU_BASE_URL", "http://127.0.0.1:8000/v1/chat/completions")
    local = resolve("unsloth/Qwen4", {})
    assert (local.provider_name, local.model.id) == ("local", "unsloth/Qwen4")
    assert str(local.provider._client.base_url).rstrip("/") == "http://127.0.0.1:8000/v1"
    assert resolve("anthropic/claude-haiku-5-5", {}).paid
    assert resolve("ollama/llama", {}).model.max_parallel_requests == 1
    assert resolve("anthropic/claude-haiku-5-5", {}).model.image_input
    assert not local.model.image_input  # unknown local models are text only, as in Pi
    monkeypatch.setenv("SHERU_IMAGE_INPUT", "1")
    assert resolve("unsloth/Qwen4", {}).model.image_input
    assert not resolve("ollama/llama", {}).model.image_input  # the variable is for `local` only
    config = {"models": {"local/big": {"context_window": 131072}}}
    assert resolve("big", config).model.context_window == 131072
    with pytest.raises(ConfigError, match="unknown kind"):
        resolve("x/y", {"providers": {"x": {"kind": "nope"}}})
    with pytest.raises(ConfigError, match="Set OPENROUTER_API_KEY"):
        monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
        resolve(
            "or/m",
            {
                "providers": {
                    "or": {
                        "kind": "openai-compat",
                        "base_url": "http://x",
                        "api_key_env": "OPENROUTER_API_KEY",
                    }
                }
            },
        )


def display() -> tuple[ChatDisplay, Console]:
    console = Console(record=True, width=80, color_system=None)
    return ChatDisplay(console, Totals(MODEL), local=True), console


async def test_tool_lines_and_diff_display():
    shown, console = display()
    await shown.emit(ToolStart(call=call("edit", path="app.py", old="a", new="b")))
    diff = "--- \n+++ \n@@ -1 +1 @@\n-a - b\n+a + b\n"
    await shown.emit(
        ToolEnd(call_id="x", output=ToolOutput(text="Edited app.py", details={"diff": diff}))
    )
    assert (
        console.export_text()
        == "▸ edit app.py\n  @@ -1 +1 @@\n  -a - b\n  +a + b\n  Edited app.py\n"
    )


async def test_long_output_is_previewed():
    shown, console = display()
    await shown.emit(ToolEnd(call_id="x", output=ToolOutput(text="\n".join(map(str, range(10))))))
    assert console.export_text() == "  0\n  1\n  2\n  … 7 more lines\n"


def test_control_characters_are_removed():
    assert clean("ok\x1b[2J\x1b]0;title\x07\rdone\x00\n\tx") == "okdone\n\tx"


def test_unknown_cost_is_not_zero():
    totals = Totals(MODEL)
    totals.add(Usage(input_tokens=5))
    assert totals.footer(local=False).endswith("cost unknown")
    assert totals.footer(local=True).endswith("local")


# Sessions


def test_continue_picks_up_the_latest_session_in_this_folder(script):
    script(reply("Noted: 42."))
    assert run("-p", "remember 42").exit_code == 0
    provider = script(reply("It was 42."))
    result = run("-c", "-p", "what number?")
    assert result.exit_code == 0 and "It was 42." in result.output
    sent = [m.text for m in provider.requests[0].messages if m.role == "user"]
    assert sent == ["remember 42", "what number?"]


def test_resume_needs_a_session_that_exists(script):
    script()
    result = run("-r", "nope", "-p", "hi")
    assert result.exit_code == 2 and "No single session" in result.output


def test_sessions_are_listed_and_deleted(script):
    script(reply("ok"))
    run("-p", "first task")
    listed = CliRunner().invoke(main.tools_app, ["sessions", "list"])
    assert "first task" in listed.output
    session_id = listed.output.split()[0]
    deleted = CliRunner().invoke(main.tools_app, ["sessions", "delete", session_id])
    assert deleted.exit_code == 0
    assert "No sessions" in CliRunner().invoke(main.tools_app, ["sessions", "list"]).output


def test_tree_branches_from_before_an_earlier_message(script):
    provider = script(reply("A"), reply("B"), reply("C"))
    typed = "one\ntwo\n/tree\n/tree 2\nthree\n"
    result = CliRunner().invoke(main.chat_app, [], input=typed)
    assert result.exit_code == 0, result.output
    assert "  1. one" in result.output and "  2. two" in result.output
    sent = [m.text for m in provider.requests[2].messages if m.role == "user"]
    assert sent == ["one", "three"]  # "two" is on the old branch
