"""The model list behind /model and /advisor, /login, and choosing from a provider's list."""

import io
import tomllib
from types import SimpleNamespace

import pytest
from rich.console import Console
from sheru_cli import auth, catalog, first_run, main
from sheru_cli.catalog import Listing, Offered
from sheru_cli.config import resolve
from sheru_cli.first_run import Listed, Prompts, run_setup

FAKE = "sk-or-test-0123456789abcdef"


def answers(*replies):
    queue = list(replies)
    said: list[str] = []
    return Prompts(ask=lambda q: queue.pop(0), secret=lambda q: FAKE, say=said.append), said


@pytest.fixture
def config_file(tmp_path, monkeypatch):
    path = tmp_path / "config" / "config.toml"
    monkeypatch.setenv("SHERU_CONFIG", str(path))
    for variable in ("OPENROUTER_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(variable, raising=False)
    return path


def fake_lister(answers: dict[str, list[str] | None]):
    asked = []

    def lister(name, settings, key):
        asked.append((name, key))
        found = answers.get(name)
        return None if found is None else [Offered(f"{name}/{m}") for m in found]

    return lister, asked


def test_every_provider_with_a_key_is_listed_and_the_rest_left_out(config_file, monkeypatch):
    auth.set_key("openrouter", "or-key")
    auth.set_key("openai", "oa-key")
    lister, asked = fake_lister({"local": ["qwen"], "openrouter": ["a/b", "c/d"], "openai": None})
    listing = catalog.available({}, lister)
    assert [m.name for m in listing.models] == ["local/qwen", "openrouter/a/b", "openrouter/c/d"]
    # OpenAI has a key but did not answer: said. Ollama is off: not worth saying.
    assert listing.problems == ["openai: could not list its models"]
    names = [name for name, _ in asked]
    assert "openrouter" in names and ("openrouter", "or-key") in asked
    # The built-in local server and Ollama share an address, so it is asked once.
    assert "ollama" not in names


def test_a_server_you_added_comes_first(config_file):
    config = {"providers": {"box": {"kind": "openai-compat", "base_url": "http://box:1/v1"}}}
    lister, asked = fake_lister({"box": ["m"], "local": ["qwen"]})
    listing = catalog.available(config, lister)
    assert [m.name for m in listing.models] == ["box/m", "local/qwen"]
    # Two servers on this computer: each is shown with its address, so they can be told apart.
    assert listing.addresses == {"box": "http://box:1/v1", "local": "http://localhost:11434/v1"}
    many = Listing(listing.models + [Offered(f"openrouter/m{n}") for n in range(30)])
    many.addresses = listing.addresses
    prompts, said = answers("")
    catalog.choose(prompts, many)
    assert "  1. box at http://box:1/v1: 1 model" in said
    assert "  3. openrouter: 30 models" in said


def test_openai_models_that_cannot_chat_are_left_out(monkeypatch):
    listed = {m: Listed() for m in ("gpt-5.5", "text-embedding-3", "gpt-image-2", "tts-1")}
    monkeypatch.setattr(first_run, "probe", lambda url, timeout, key: listed)
    settings = {"kind": "openai-responses", "base_url": "https://api.openai.com/v1"}
    assert catalog.list_provider("openai", settings, "k") == [Offered("openai/gpt-5.5")]


def test_a_server_that_says_a_model_sees_images_is_believed(monkeypatch):
    monkeypatch.setattr(first_run, "probe", lambda url, timeout, key: {"qwen": Listed(9, True)})
    settings = {"kind": "openai-compat", "base_url": "http://localhost:8000/v1"}
    (model,) = catalog.list_provider("local", settings, None)
    assert model.settings() == {"context_window": 9, "image_input": True}
    assert main.with_reported({}, model.name, model.settings())["models"][model.name] == {
        "context_window": 9,
        "image_input": True,
    }


@pytest.mark.parametrize("stop", [KeyboardInterrupt, EOFError])
def test_cancelling_the_list_returns_to_the_chat(config_file, monkeypatch, stop):
    monkeypatch.setattr(catalog, "available", lambda config: Listing([Offered("local/qwen")]))

    def ask(question):
        raise stop

    reader = SimpleNamespace(ask=ask, ask_hidden=ask)
    out = io.StringIO()
    console = Console(file=out, width=200)
    resolved = SimpleNamespace(label="local/qwen")
    features = SimpleNamespace(trusted=False)
    agent = SimpleNamespace(advisor=None)
    assert main.pick_model(None, console, agent, None, resolved, reader, features) is resolved
    main.pick_advisor(console, agent, reader, features)
    assert out.getvalue().count("Nothing changed.") == 2


def test_a_reported_context_length_comes_along(monkeypatch):
    listed = {"a/b": Listed(1_000_000), "a/b:batch": Listed(1_000_000)}  # batch copies: left out
    monkeypatch.setattr(first_run, "probe", lambda url, timeout, key: listed)
    settings = {"kind": "openai-compat", "base_url": "https://openrouter.ai/api/v1", "paid": True}
    (model,) = catalog.list_provider("openrouter", settings, "k")
    assert model.settings() == {"context_window": 1_000_000}


MANY = [
    Offered("local/qwen"),
    *[Offered(f"openrouter/vendor/model-{n}") for n in range(30)],
    Offered("openrouter/anthropic/claude-opus-5.5", 1_000_000),
    Offered("anthropic/claude-opus-5-5", 1_000_000),
]


def test_a_long_list_starts_from_the_providers():
    prompts, said = answers("2", "+", "31")  # openrouter, its second page, the 31st
    assert catalog.choose(prompts, Listing(MANY)) == MANY[31]
    assert said[:4] == [
        "33 models from 3 providers:",
        "  1. local: 1 model",
        "  2. openrouter: 31 models",
        "  3. anthropic: 1 model",
    ]
    assert "  Showing 1-20 of 31. + shows more, - goes back." in said
    assert "  31. openrouter/anthropic/claude-opus-5.5  (1,000,000 tokens)" in said


def test_words_search_every_provider_in_any_order():
    prompts, said = answers("openrouter/claude", "1")
    assert catalog.choose(prompts, Listing(MANY)) == MANY[31]
    assert catalog.matching(MANY, "opus claude") == MANY[31:]
    assert catalog.matching(MANY, "OPUS 5-5") == [MANY[32]]


def test_a_whole_name_or_a_single_match_chooses_at_once():
    prompts, _ = answers("openrouter/anthropic/claude-opus-5.5")
    assert catalog.choose(prompts, Listing(MANY)) == MANY[31]
    prompts, _ = answers("model-29")
    assert catalog.choose(prompts, Listing(MANY)) == MANY[30]
    prompts, _ = answers("local/qwen")  # a whole name, though "qwen" is in no other name
    assert catalog.choose(prompts, Listing(MANY)) == MANY[0]


def test_a_miss_stays_where_you_were():
    prompts, said = answers("1", "nothing-like-it", "1")
    assert catalog.choose(prompts, Listing(MANY)) == MANY[0]
    assert "No model name has all of: nothing-like-it. Try fewer words." in said
    assert said.count("  1. local/qwen") == 1  # not shown again after the miss


def test_a_short_list_is_shown_at_once_and_enter_keeps():
    prompts, said = answers("")
    assert catalog.choose(prompts, Listing(MANY[:3]), keep="local/qwen") is None
    assert said[0] == "  1. local/qwen"


def test_an_empty_list_says_how_to_add_a_provider():
    prompts, said = answers()
    assert catalog.choose(prompts, Listing()) is None
    assert any("/login" in line for line in said)


def test_a_server_at_an_address_is_saved_and_resolves(config_file):
    prompts, said = answers("https://models.example.com/v1", "", "y", "1")  # paste the key
    name = first_run.add_server(prompts, probe=lambda url, key=None: None)
    assert name == "models"
    saved = tomllib.loads(config_file.read_text())["providers"]["models"]
    assert saved == {
        "kind": "openai-compat",
        "base_url": "https://models.example.com/v1",
        "paid": True,
        "api_key_env": "MODELS_API_KEY",
    }
    assert auth.key_for("models") == FAKE
    resolved = resolve("models/some-model", {"providers": {"models": saved}})
    assert resolved.paid and resolved.provider._client.api_key == FAKE


def test_a_local_server_needs_no_key_and_is_free(config_file):
    prompts, _ = answers("http://localhost:9000/v1", "studio", "")
    first_run.add_server(prompts, probe=lambda url, key=None: {"m": Listed()})
    saved = tomllib.loads(config_file.read_text())["providers"]["studio"]
    assert saved == {"kind": "openai-compat", "base_url": "http://localhost:9000/v1"}


def chat_reader(*replies):
    queue = list(replies)
    return SimpleNamespace(ask=lambda q: queue.pop(0), ask_hidden=lambda q: FAKE)


def test_login_stores_a_key_without_changing_the_model(config_file):
    out = io.StringIO()
    added = main.login_command(Console(file=out, width=200), chat_reader("1", "2"))  # paste
    assert added == "openrouter"  # its models are offered next
    assert auth.key_for("openrouter") == FAKE
    assert not config_file.exists()


def test_logout_removes_a_stored_key(config_file):
    auth.set_key("openai", "k")
    out = io.StringIO()
    main.logout_command("openai", Console(file=out, width=200))
    assert auth.key_for("openai") is None and "Removed the key for openai" in out.getvalue()


def test_saving_a_choice_keeps_your_own_settings(config_file):
    first_run.write_config(
        {"model": "local/qwen", "models": {"openrouter/a/b": {"context_window": 5}}}, config_file
    )
    console = Console(file=io.StringIO())
    main.save_choice(console, Offered("openrouter/a/b", 1_000_000), advisor=False)
    main.save_choice(console, Offered("anthropic/claude-opus-5-5", 1_000_000), advisor=True)
    saved = tomllib.loads(config_file.read_text())
    assert saved["model"] == "openrouter/a/b"
    assert saved["models"]["openrouter/a/b"] == {"context_window": 5}  # yours, not reported
    assert saved["advisor"]["model"] == "anthropic/claude-opus-5-5"
    assert saved["models"]["anthropic/claude-opus-5-5"] == {"context_window": 1_000_000}


def test_a_reported_length_is_used_unless_you_set_one():
    config = {"models": {"x/y": {"context_window": 5}}}
    assert main.with_reported(config, "x/y", {"context_window": 9})["models"]["x/y"] == {
        "context_window": 5
    }
    assert main.with_reported({}, "x/z", {"context_window": 9})["models"]["x/z"] == {
        "context_window": 9
    }


def test_setup_can_choose_from_the_providers_list(config_file, monkeypatch):
    monkeypatch.setattr(
        catalog,
        "list_provider",
        lambda name, settings, key: [Offered("openrouter/x/small"), Offered("openrouter/y/big", 7)],
    )
    # OpenRouter, paste a key, the full list, "big", its number, no advisor.
    prompts, _ = answers("2", "2", "1", "big", "1", "n")
    run_setup(prompts, sign_in=lambda say: "unused")
    saved = tomllib.loads(config_file.read_text())
    assert saved["model"] == "openrouter/y/big"
    assert saved["models"]["openrouter/y/big"] == {"context_window": 7}
    assert auth.key_for("openrouter") == FAKE


def test_a_server_on_port_8000_is_found_and_asked_once(config_file):
    lister, asked = fake_lister({"llama": ["qwen"]})
    assert [m.name for m in catalog.available({}, lister).models] == ["llama/qwen"]
    # Added by /login as 127.0.0.1: the same server as the built-in llama, so asked once.
    config = {
        "providers": {"mine": {"kind": "openai-compat", "base_url": "http://127.0.0.1:8000/v1"}}
    }
    lister, asked = fake_lister({"mine": ["qwen"], "llama": ["qwen"]})
    assert [m.name for m in catalog.available(config, lister).models] == ["mine/qwen"]


def test_advisor_remove_takes_it_out_and_turns_it_off(config_file):
    first_run.write_config({"model": "local/q", "advisor": {"model": "x/y"}}, config_file)
    turned = []
    agent = SimpleNamespace(advisor=SimpleNamespace(), use_advisor=turned.append)
    out = io.StringIO()
    main.advisor_command("remove", Console(file=out, width=200), agent, None)
    assert "advisor" not in tomllib.loads(config_file.read_text())
    assert turned == [False] and "off for the rest of this session" in out.getvalue()


def test_a_missing_local_model_says_which_server_has_it(config_file):
    config = {
        "providers": {
            "qwen-local": {"kind": "openai-compat", "base_url": "http://127.0.0.1:8000/v1"}
        }
    }
    lister, _ = fake_lister({"local": ["qwen-hermes"], "qwen-local": ["qwen-local"]})
    error = "Model server error 404: Error code: 404 - model 'qwen-local' not found"
    hint = main.missing_model_hint("local/qwen-local", error, config, lister)
    assert hint == (
        "local at http://localhost:11434/v1 has no model qwen-local. "
        "qwen-local at http://127.0.0.1:8000/v1 has it: /model qwen-local/qwen-local"
    )
    assert "/model lists" in main.missing_model_hint("local/nowhere", error, config, lister)
    # Other errors, and hosted providers, get no hint.
    assert (
        main.missing_model_hint("local/qwen-local", "Model server error 500", config, lister)
        is None
    )
    assert main.missing_model_hint("openrouter/x/y", error, config, lister) is None


def test_the_status_line_names_the_provider():
    from sheru_ai import ModelProfile
    from sheru_cli.render import Totals

    model = ModelProfile(id="qwen-local", context_window=1000, max_output_tokens=100)
    assert (
        Totals(model, "qwen-local/qwen-local")
        .footer(local=True)
        .startswith("qwen-local/qwen-local · context 0")
    )
    assert Totals(model).footer(local=True).startswith("qwen-local · context")


def test_a_server_added_twice_is_saved_once(config_file):
    prompts, _ = answers("http://127.0.0.1:9000/v1", "qwen", "")
    first_run.add_server(prompts, probe=lambda url, key=None: None)
    prompts, said = answers("http://localhost:9000/v1/")  # the same server, written another way
    assert first_run.add_server(prompts) == "qwen"
    assert "That server is already added, as qwen." in said
    assert list(tomllib.loads(config_file.read_text())["providers"]) == ["qwen"]
    # The built-in presets count too: port 8000 is llama.
    prompts, said = answers("http://localhost:8000/v1")
    config_file.unlink()
    assert first_run.add_server(prompts) == "llama"


def test_after_login_only_that_providers_models_are_offered(config_file, monkeypatch):
    many = Listing([Offered("local/a"), Offered("qwen/b"), Offered("qwen/c")])
    monkeypatch.setattr(catalog, "available", lambda config: many)
    offered = []
    monkeypatch.setattr(catalog, "choose", lambda prompts, listing, keep: offered.append(listing))
    out = io.StringIO()
    resolved = SimpleNamespace(label="local/a")
    reader = chat_reader()
    features = SimpleNamespace(trusted=False)
    main.pick_model(None, Console(file=out), None, None, resolved, reader, features, only="qwen")
    assert [m.name for m in offered[0].models] == ["qwen/b", "qwen/c"]
    assert "Choose one of qwen's models" in out.getvalue()
