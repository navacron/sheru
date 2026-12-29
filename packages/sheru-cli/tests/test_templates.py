"""Prompt templates: Markdown files that become commands."""

from sheru_cli import templates


def write(folder, name, text):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text)


def test_arguments_fill_the_placeholders(tmp_path):
    write(tmp_path, "review.md", "---\ndescription: Review a change\n---\nReview $1, then $@.")
    template = templates.parse(tmp_path / "review.md")
    assert template.description == "Review a change"
    assert templates.expand(template, '"error handling" tests') == (
        "Review error handling, then error handling tests."
    )


def test_defaults_and_arguments_put_at_the_end(tmp_path):
    write(tmp_path, "focus.md", "Focus on ${1:-correctness}. Also ${@:-nothing else}.")
    write(tmp_path, "plain.md", "# Explain\nExplain this code.")
    focus = templates.parse(tmp_path / "focus.md")
    assert templates.expand(focus, "") == "Focus on correctness. Also nothing else."
    plain = templates.parse(tmp_path / "plain.md")
    assert plain.description == "Explain"  # the first line, without a description
    assert templates.expand(plain, "main.py") == "# Explain\nExplain this code.\n\nmain.py"
    assert templates.expand(plain, "") == "# Explain\nExplain this code."
    assert templates.split("it's \"odd") == ["it's", '"odd']  # an open quote stays text


def test_project_templates_need_trust_and_commands_keep_their_names(tmp_path, monkeypatch):
    user = tmp_path / "user"
    monkeypatch.setenv("SHERU_USER_PROMPTS", str(user))
    write(user, "review.md", "Mine")
    write(user, "help.md", "Clashes")
    write(tmp_path / ".sheru" / "prompts", "review.md", "The project's")
    found, warnings = templates.find(tmp_path, trusted=False, builtin={"/help"})
    assert found["review"].body == "Mine" and "help" not in found
    assert warnings == ["Prompt help.md skipped: /help is a command"]
    found, _ = templates.find(tmp_path, trusted=True, builtin={"/help"})
    assert found["review"].body == "The project's"
