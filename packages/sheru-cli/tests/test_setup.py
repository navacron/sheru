"""First-run setup, OpenRouter sign-in, and the advisor's settings."""

import base64
import hashlib
import stat
import threading
import tomllib
import urllib.parse
import urllib.request

import pytest
from sheru_cli import auth, first_run, main
from sheru_cli.config import ConfigError, advisor_settings, resolve
from sheru_cli.first_run import Prompts, dump_toml, run_setup
from sheru_cli.signin import pkce_pair, sign_in_openrouter
from typer.testing import CliRunner

FAKE = "sk-or-test-0123456789abcdef"


def answers(*replies, secret=FAKE):
    queue = list(replies)
    said = []
    return Prompts(ask=lambda q: queue.pop(0), secret=lambda q: secret, say=said.append), said


@pytest.fixture
def config_file(tmp_path, monkeypatch):
    path = tmp_path / "config" / "config.toml"
    monkeypatch.setenv("SHERU_CONFIG", str(path))
    for variable in ("OPENROUTER_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(variable, raising=False)
    return path


def test_a_local_server_is_found_and_saved(config_file):
    servers = {"http://localhost:8000/v1": ["qwen-a", "qwen-b"]}
    prompts, said = answers(
        "1", "1", "2", "65536", "n"
    )  # local, server 1, model 2, window, no advisor
    run_setup(prompts, probe=servers.get)
    saved = tomllib.loads(config_file.read_text())
    assert saved["model"] == "local/qwen-b"
    assert saved["providers"]["local"]["base_url"] == "http://localhost:8000/v1"
    assert saved["models"]["local/qwen-b"]["context_window"] == 65536
    assert "advisor" not in saved and not auth.load()
    assert any(
        "llama-server or vLLM at http://localhost:8000/v1: 2 model(s)" in line for line in said
    )
    assert resolve(None, saved).label == "local/qwen-b"  # what was written is what Sheru reads


def test_a_hybrid_setup_keeps_the_key_out_of_the_config(config_file):
    servers = {"http://localhost:11434/v1": ["llama"]}
    # local Ollama with its one model and the default window; then an advisor on OpenRouter with
    # a pasted key (option 2, after sign-in), and a model typed in (option 3, another model).
    prompts, _ = answers("1", "1", "1", "", "y", "2", "2", "3", "vendor/big-model")
    run_setup(prompts, probe=servers.get, sign_in=lambda say: "unused")
    text = config_file.read_text()
    saved = tomllib.loads(text)
    assert saved["model"] == "local/llama"
    assert saved["advisor"] == {"model": "openrouter/vendor/big-model", "max_calls": 3}
    assert FAKE not in text
    assert auth.key_for("openrouter") == FAKE
    assert stat.S_IMODE(auth.auth_path().stat().st_mode) == 0o600
    worker = resolve(None, saved)
    chosen = advisor_settings(saved, worker)
    assert chosen.resolved.label == "openrouter/vendor/big-model"
    assert chosen.confirm  # another provider: ask before the first call


def test_an_existing_config_is_kept_unless_you_say_so(config_file):
    config_file.parent.mkdir(parents=True)
    config_file.write_text('model = "anthropic/claude-haiku-5-5"\n')
    prompts, said = answers("")  # Enter: the default is Nothing
    assert run_setup(prompts) is None
    assert config_file.read_text() == 'model = "anthropic/claude-haiku-5-5"\n'
    assert "  1. The working model (now anthropic/claude-haiku-5-5)" in said


def test_openrouter_suggests_the_newest_claude_and_openai_models(config_file):
    prompts, said = answers("2", "2", "", "n")  # OpenRouter, paste a key, Enter: the first model
    run_setup(prompts, sign_in=lambda say: "unused")
    assert (
        tomllib.loads(config_file.read_text())["model"]
        == "openrouter/~anthropic/claude-opus-latest"
    )
    assert "  2. ~openai/gpt-astra-latest" in said
    assert resolve(None, tomllib.loads(config_file.read_text())).model.id == (
        "~anthropic/claude-opus-latest"
    )


def test_only_the_advisor_can_be_changed(config_file):
    config_file.parent.mkdir(parents=True)
    config_file.write_text(
        'model = "local/qwen"\n\n[providers.local]\nkind = "openai-compat"\n'
        'base_url = "http://localhost:8000/v1"\n\n[advisor]\nmodel = "anthropic/claude-haiku-5-5"\n'
        "max_calls = 2\n"
    )
    # Change the advisor: Anthropic, paste a key, Opus.
    prompts, _ = answers("2", "3", "1", "3")
    run_setup(prompts, which=lambda name: None)
    saved = tomllib.loads(config_file.read_text())
    assert saved["model"] == "local/qwen"  # the working model is kept
    assert saved["providers"]["local"]["base_url"] == "http://localhost:8000/v1"
    assert saved["advisor"] == {"model": "anthropic/claude-opus-5-5", "max_calls": 2}


def test_an_advisor_on_a_second_local_server_keeps_both(config_file):
    config_file.parent.mkdir(parents=True)
    config_file.write_text(
        'model = "local/qwen"\n\n[providers.local]\nkind = "openai-compat"\n'
        'base_url = "http://localhost:8000/v1"\n'
    )
    servers = {"http://localhost:11434/v1": ["big"]}
    prompts, _ = answers("2", "1", "1", "1", "")  # add an advisor on Ollama, its model
    run_setup(prompts, probe=servers.get)
    saved = tomllib.loads(config_file.read_text())
    assert saved["providers"]["local"]["base_url"] == "http://localhost:8000/v1"
    assert saved["providers"]["local-advisor"]["base_url"] == "http://localhost:11434/v1"
    assert saved["advisor"]["model"] == "local-advisor/big"


def test_the_advisor_can_be_removed(config_file):
    config_file.parent.mkdir(parents=True)
    config_file.write_text(
        'model = "anthropic/claude-haiku-5-5"\n\n[advisor]\nmodel = "anthropic/claude-opus-5-5"\n'
        "max_calls = 2\n"
    )
    prompts, said = answers("3")  # Remove the advisor
    run_setup(prompts)
    saved = tomllib.loads(config_file.read_text())
    assert saved == {"model": "anthropic/claude-haiku-5-5", "advisor": {"max_calls": 2}}
    assert advisor_settings(saved, resolve(None, saved)) is None


def test_the_old_setup_command_points_to_the_chat(capsys, monkeypatch):
    monkeypatch.setattr("sys.argv", ["sheru", "setup"])
    with pytest.raises(SystemExit) as stopped:
        main.main()
    assert stopped.value.code == 2 and "/setup" in capsys.readouterr().out


def test_a_key_can_come_from_a_variable(config_file):
    prompts, _ = answers(
        "4", "2", "", "gpt-model", "n"
    )  # OpenAI; key from a variable; default name
    run_setup(prompts)
    assert auth.load()["openai"]["key"] == "$OPENAI_API_KEY"


def test_toml_round_trips():
    data = {
        "model": "local/x",
        "providers": {"local": {"kind": "openai-compat", "base_url": "http://h:1/v1"}},
        "models": {"local/x": {"context_window": 1, "extra_body": {"a": {"b": True}}}},
        "advisor": {"model": "anthropic/claude-opus-5-5", "max_calls": 2, "confirm": False},
    }
    assert tomllib.loads(dump_toml(data)) == data


def test_the_pkce_challenge_is_the_hash_of_the_verifier():
    verifier, challenge = pkce_pair()
    digest = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=")
    assert challenge == digest.decode() and len(verifier) >= 43


def test_openrouter_sign_in_trades_the_code_for_a_key():
    posted = {}

    def browser(url):
        # The browser comes back to the loopback address OpenRouter was given.
        callback = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["callback_url"][0]
        stray = callback.rsplit("/", 1)[0] + "/wrong"
        threading.Thread(target=lambda: fetch(stray), daemon=True).start()
        threading.Thread(target=lambda: fetch(callback + "?code=the-code"), daemon=True).start()

    def post(url, body):
        posted.update(body, url=url)
        return {"key": FAKE}

    key = sign_in_openrouter(lambda text: None, open_url=browser, post=post, wait=10)
    assert key == FAKE
    assert posted["code"] == "the-code" and len(posted["code_verifier"]) >= 43
    assert posted["code_challenge_method"] == "S256" and posted["url"].endswith("/auth/keys")


def fetch(url):
    try:
        urllib.request.urlopen(url, timeout=5).read()
    except Exception:
        pass


def test_advisor_settings_are_checked(monkeypatch):
    worker = resolve("local-model", {})
    assert advisor_settings({}, worker) is None
    with pytest.raises(ConfigError, match="unknown keys: maxcalls"):
        advisor_settings({"advisor": {"model": "local/x", "maxcalls": 2}}, worker)
    with pytest.raises(ConfigError, match="max_calls must be"):
        advisor_settings({"advisor": {"model": "local/x", "max_calls": 0}}, worker)
    same = advisor_settings({"advisor": {"model": "local/big"}}, worker)
    assert same.resolved.label == "local/big" and not same.confirm  # same provider: no question
    monkeypatch.setenv("SHERU_ADVISOR", "0")
    assert advisor_settings({"advisor": {"model": "local/big"}}, worker) is None


def test_print_mode_with_nothing_configured_says_how(monkeypatch, tmp_path):
    monkeypatch.setenv("SHERU_CONFIG", str(tmp_path / "none.toml"))
    monkeypatch.delenv("SHERU_MODEL", raising=False)
    monkeypatch.delenv("SHERU_BASE_URL", raising=False)
    result = CliRunner().invoke(main.chat_app, ["-p", "hi"])
    assert result.exit_code == 2 and "Run `sheru` in a terminal" in result.output


def test_auth_list_never_shows_a_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    auth.set_key("openrouter", FAKE)
    result = CliRunner().invoke(main.tools_app, ["auth", "list"])
    assert "openrouter: key set" in result.output and FAKE not in result.output
    assert first_run.KEY_VARIABLES["openrouter"] == "OPENROUTER_API_KEY"


def test_input_ending_stops_setup_cleanly(config_file):
    def ended(question):
        raise EOFError

    said = []
    assert run_setup(Prompts(ask=ended, say=said.append)) is None
    assert "Setup stopped" in said[-1] and not config_file.exists()


def test_a_paid_check_needs_a_typed_yes(config_file):
    checked = []
    prompts, _ = answers("4", "2", "", "gpt-model", "n", "")  # Enter at "Check now?"
    run_setup(prompts, check=checked.append)
    assert checked == []


def test_two_local_servers_keep_their_own_addresses(config_file):
    servers = {"http://localhost:11434/v1": ["small"], "http://localhost:8000/v1": ["big"]}
    # Ollama's model as the worker, then the server on port 8000 as the advisor.
    prompts, _ = answers("1", "1", "1", "", "y", "1", "2", "1", "")
    run_setup(prompts, probe=servers.get)
    saved = tomllib.loads(config_file.read_text())
    assert saved["providers"]["local"]["base_url"] == "http://localhost:11434/v1"
    assert saved["providers"]["local-advisor"]["base_url"] == "http://localhost:8000/v1"
    assert saved["advisor"]["model"] == "local-advisor/big"
    assert advisor_settings(saved, resolve(None, saved)).resolved.label == "local-advisor/big"


def test_a_reported_context_length_is_the_default(config_file):
    servers = {"http://localhost:8000/v1": {"qwen": first_run.Listed(102_400)}}
    prompts, said = answers("1", "1", "1", "", "n", "")
    run_setup(prompts, probe=servers.get)
    saved = tomllib.loads(config_file.read_text())
    assert saved["models"]["local/qwen"]["context_window"] == 102_400
    assert any("holds 102400 tokens" in line for line in said)


def test_probe_reads_the_reported_length(monkeypatch):
    import io
    import json

    from sheru_cli import first_run

    body = {
        "data": [
            {"id": "a", "max_model_len": 8192, "vision": True},
            {"id": "b", "meta": {"n_ctx_train": 9}},
            {"id": "c", "input_modalities": ["text", "image"]},
        ]
    }
    monkeypatch.setattr(
        first_run.urllib.request,
        "urlopen",
        lambda url, timeout: io.BytesIO(json.dumps(body).encode()),
    )
    assert first_run.probe("http://x/v1") == {
        "a": first_run.Listed(8192, images=True),
        "b": first_run.Listed(None),
        "c": first_run.Listed(None, images=True),
    }


def test_a_local_model_that_sees_images_gets_image_input(config_file):
    servers = {"http://localhost:8000/v1": {"qwen": first_run.Listed(102400, images=True)}}
    prompts, said = answers("1", "1", "1", "", "n")  # local, server, model, its window
    run_setup(prompts, probe=servers.get)
    saved = tomllib.loads(config_file.read_text())
    assert saved["models"]["local/qwen"] == {"context_window": 102400, "image_input": True}
    assert resolve(None, saved).model.image_input
    assert any("can see images" in line for line in said)
