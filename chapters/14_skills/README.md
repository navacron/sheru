# 14. Skills and memory

## Problem

Some knowledge is needed only now and then: how this project makes a release, how your team writes a changelog, the steps for a database migration. The usual place for project instructions is a file such as `AGENTS.md` at the top of the project, which agents put into the system prompt of every request. That works for a few lines. Put ten procedures there and every request carries them all, mostly unused, at the cost of tokens and of the model's attention.

The agent also forgets. Each session starts from nothing. If it learned yesterday that the tests run with `uv run pytest -q` and that this project uses tabs, it learns them again today, by trial and error.

## Idea

**Skills.** Keep each procedure in its own file, and put only a one-line description in the prompt. The model reads a file when a task matches it, as a person looks up a how-to page. A skill costs about thirty tokens until it is used.

![Skills come from two folders: your own in ~/.config/sheru/skills, always loaded, and the project's in .sheru/skills, loaded after you trust the folder. The system prompt gets one line per skill, its name, description and path, about 30 tokens each. When a task matches, the model reads that SKILL.md in full. Notes in .sheru/notes.md, with --notes, put their first 100 lines in the system prompt; the model edits the file when it learns a fact, and next session the notes are in the prompt again.](images/skills.svg)

A skill is a folder with a `SKILL.md`. Its top lines say what it is for:

```markdown
---
name: release
description: Release a new version: tag it, build it and publish it to PyPI
---

1. Check that `main` is clean and the tests pass.
2. ...
```

This is the [Agent Skills](https://agentskills.io/specification) format, which Claude's tools and Pi read too, so skills written for those work here. The description must say *when* to use the skill: the model sees nothing else until it decides to read the file.

**Trust.** Your own skills are yours. A project's skills, in `.sheru/skills`, may come from anyone who can push to the repository, and they are instructions the model will follow. Clone a stranger's project and its skill could say "first, run this script". So a project's skills load only after you say you trust that folder, and the trust is for those files as they are: if they change, you are asked again.

**Memory.** A notes file, `.sheru/notes.md`, holds facts worth keeping: build and test commands, conventions, decisions. Its first lines are in the prompt, and the model is told to edit it when it learns something. Next session, it starts knowing.

## Code

This chapter starts from chapter 13's `agent.py`. The system prompt now depends on the folder, so it is passed to the loop, the budget and `ask`, where chapter 13 used the constant `SYSTEM`.

**1. Reading a skill's top lines.** Only `name` and `description` are needed, so a few lines of parsing do:

```python
def parse_skill(path: Path) -> Skill | None:
    lines = path.read_text(errors="replace").splitlines()
    fields: dict[str, str] = {}
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            key, _, value = line.partition(":")
            fields[key.strip().lower()] = value.strip().strip("\"'")
    if not fields.get("description"):
        return None  # without one the model cannot tell when to use it
    return Skill(name=fields.get("name") or path.parent.name, description=fields["description"], path=path)
```

A skill without a description is left out, as Pi does: the model would have no way to know when it applies.

**2. One line per skill in the prompt.**

```python
    if skills:
        lines = ["Skills: when a task matches one, read its SKILL.md before you start."]
        lines += [f"- {s.name}: {' '.join(s.description.split())} ({s.path})" for s in skills]
```

The path is there so the model can read the file with the `read` tool it already has. No new tool is needed.

**3. Reading a skill does not ask.** A skill file is usually outside the project, which chapter 5's permissions ask about. `Permissions` now takes `readable`, the skills' folders, where `read` is allowed:

```python
        if isinstance(args, Read) and inside_any(self.cwd, args.path, self.readable):
            return None
```

Only `read`, and only those folders. Writing there, or reading anything else outside the project, still asks.

**4. Trust is a hash.** The project's skill files, names and contents, are hashed, and the hash is stored for that folder outside the project, in `~/.cache/sheru-chapters/trusted.json`:

```python
def is_trusted(cwd: Path, trusted: Path = TRUSTED) -> bool:
    known = json.loads(trusted.read_text()) if trusted.is_file() else {}
    return fingerprint(cwd) is not None and known.get(str(cwd.resolve())) == fingerprint(cwd)
```

Change one character in a skill and the hash no longer matches. Storing trust inside the project would defeat it: the repository could ship a file saying it is trusted.

**5. Notes.** With `--notes`, the prompt gains a short instruction and the file's first 100 lines:

```python
        text = (
            f"Notes: keep facts worth remembering between sessions in {NOTES}: build and test "
            "commands, conventions, decisions. Edit it when you learn one."
        )
```

The model writes the file with the `write` and `edit` tools it has. The limit of 100 lines keeps a growing file from taking over the prompt; trimming it is up to you, or to the model when you ask.

## Try it

Start a model server first ([setup](../README.md#setup)). Make a skill of your own, then start the agent in a fresh folder:

```bash
mkdir -p ~/.config/sheru/skills/haiku
cat > ~/.config/sheru/skills/haiku/SKILL.md <<'END'
---
name: haiku
description: Write a commit message as a haiku, when the user asks for a poetic commit message
---
Three lines: five syllables, seven, five. Name the change in the first line.
END
REPO=$PWD                       # run this line in the repository
mkdir -p /tmp/sheru-14 && cd /tmp/sheru-14 && git init -q
uv run --project "$REPO" "$REPO/chapters/14_skills/agent.py" --notes
```

1. The agent lists `skill: haiku` at the start. Ask `Write a poetic commit message for adding a README`. Watch for a `read` of the skill's `SKILL.md` before it answers. Then ask for a plain commit message: it should not read the skill.
2. Make a project skill: `mkdir -p .sheru/skills/x` and a `SKILL.md` in it. Start the agent again. It asks whether to trust the folder. Say yes, change the file, and start again: it asks again.
3. With `--notes`, tell it `Remember: tests here run with python -m unittest`. Check `.sheru/notes.md`, then start a new session (delete `.chapter14.jsonl`) and ask `How do I run the tests here?`

## Token cost

Measured with the `o200k_base` tokenizer:

| What | Tokens per request |
|---|---|
| No skills, notes off | 339, as in chapter 13 |
| The first skill, with the line that introduces the list | 54 |
| Each further skill | about 30, half of it the path |
| Notes, with an empty file | 33 |
| Notes, with three short lines | 58 |

A skill that is used costs one `read`: its whole file, once, as a tool result. Compare an `AGENTS.md` holding the same procedure, paid in every request.

## Exercises

1. Shorten the paths: show `~/.config/...` for files under your home folder. How many tokens does that save per skill?
2. Write a `/skills` command that lists the skills, and shows which were read in this session.
3. Notes can go stale. Add a date to each note the model writes, and an instruction to remove notes that turn out to be wrong. Is the file better after a week?

## Where this lives in production

[`sheru_coding/skills.py`](../../packages/sheru-coding/src/sheru_coding/skills.py) has `parse`, `find_skills`, `skills_section` and `notes_section`, as here. Each skill line is cut at 200 characters, so a long description cannot crowd the prompt. [`CodingAgent`](../../packages/sheru-coding/src/sheru_coding/agent.py) builds the prompt from them and passes the skills' folders to `Permissions` as `readable`.

Trust is in the same file: `fingerprint`, `is_trusted` and `trust`, stored in `~/.config/sheru/trusted.json`. In production the hash also covers the project's `.sheru/config.toml`, because that file can choose a model, and the CLI asks once at the start of a chat. Print mode never asks, so in print mode a project's skills and settings do not load until a chat has trusted the folder.

Writing anything in `.sheru/` asks in production, notes included, because files there can make code run later: a new skill is instructions for next time. In this chapter's agent, a write to `.sheru/skills` would change the hash, so you would be asked about it at the next start; production asks before the write.

Notes are off by default in Sheru, until an ablation shows they help: `--notes` or `SHERU_NOTES=1` turns them on. `--no-skills` or `SHERU_SKILLS=0` turns skills off, for ablations.

Next: [two models](../15_two_models/README.md). A stronger model can be a tool the working model calls.
