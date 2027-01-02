# 04. sheru-coding

This package turns the general loop into a coding agent. Subagents and MCP are in [05](05-subagents-and-mcp.md).

```python
from collections.abc import Awaitable, Callable
from pathlib import Path

from pydantic import BaseModel
from sheru_agent import AgentEvent
from sheru_ai import ModelProfile, Provider


class ApprovalRequest(BaseModel):
    tool_name: str
    summary: str  # for example, the full shell command
    reason: str  # why Sheru is asking
    remember_key: str | None = None  # None means "always" is not offered


class ApprovalReply(BaseModel):
    allow: bool
    remember_for_session: bool = False


Approver = Callable[[ApprovalRequest], Awaitable[ApprovalReply]]


class CodingAgent:
    """Joins the loop, tools, permissions, context manager and session store."""

    def __init__(
        self,
        provider: Provider,
        model: ModelProfile,
        cwd: Path,
        approver: Approver | None,  # None: anything that would ask is denied
        emit: Callable[[AgentEvent], Awaitable[None]],
        session_id: str | None = None,
        yolo: bool = False,
    ) -> None: ...

    async def prompt(self, text: str) -> None: ...

    async def compact(self, instructions: str = "") -> None: ...
```

## Core tools

| Tool | Arguments | Behavior |
|---|---|---|
| `read` | `path`, `offset?`, `limit?` | Returns text from a line offset. Says how to continue if cut short. Returns PNG, JPEG, GIF and WebP files as images. Rejects other binary files |
| `write` | `path`, `content` | Creates or replaces a file, creating parent folders |
| `edit` | `path`, `old`, `new` | Replaces one exact match. Zero or several matches is an error that says how many were found |
| `bash` | `command`, `timeout?` | Runs in the project folder, streams output, returns the exit code. Default timeout is 120 seconds |

- `read` calls can run in parallel; the other three are sequential.
- Search uses `rg` through `bash`, falling back to `grep`. There is no separate search tool.
- `write` and `edit` replace files atomically and keep line endings and permissions.
- Editing a file that changed on disk since it was last read fails with a request to read it again.
- A shell timeout or cancellation stops the whole process group.
- By default the group is also stopped when the command ends, so nothing it started in the background outlives it. With `SHERU_KEEP_BACKGROUND=1`, as in Pi, background jobs keep running until a timeout, a cancel or Sheru's exit, and the command returns when the shell does, even if a background job still holds its output. Which is the default waits for [ablation 002](../../evals/ablations/002-background-processes.md).

**Images.** `read` recognizes the four formats Claude accepts by their first bytes, not by file name. The result is one line naming the file, its format and size, plus the image, so the model can tell several images apart.

- **Over 5 MB:** refused, with a suggestion to shrink the file with a command first. Claude's own limit is 10 MB in base64, and it scales large images down itself, so Sheru needs no image library.
- **Model without image input:** `read` says that this model cannot see images, as a plain result, not an error. Then the model can look for another way, such as text in the file's metadata, instead of retrying.
- **Cost:** Claude counts about one token per 28×28-pixel patch, so a 640×640 image costs about 530 tokens. The output cap does not apply to images.

Pi's `read` (`coding-agent/src/core/tools/read.ts`) works the same way, but also resizes images, because it supports providers with stricter limits.

## Token budget

| Part | Limit |
|---|---|
| System prompt and four core tools | 1,500 tokens |
| Each optional feature, when enabled | 200 tokens |
| Each skill, MCP server or agent type listed | One line, cut at 200 characters |

A test counts these with `tiktoken`'s `o200k_base` and fails if a limit is exceeded. That is a fixed ruler for catching growth. Actual vendor counts differ and are recorded by evals. Your `AGENTS.md` is not in the budget, but the CLI shows its size.

The system prompt contains, in order: role (one sentence), a few working rules, the project folder and operating system, `AGENTS.md`, then lists of skills, MCP servers and agent types. It has no clock time or other changing values. It does not repeat what tool descriptions already say.

## Context

Three steps, cheapest first.

1. **Cap output as it arrives.** A result keeps at most 2,000 lines or 50 KB, or one eighth of the usable context if that is smaller. `bash` keeps the end, since errors usually appear there; `read` keeps the beginning. Whenever a result is cut, by the tool or by this cap, the whole output is saved to a new file only its owner can read, and the result names it, so the model can search it instead of running the command again.
2. **Elide old results.** When context passes the limit, tool results older than the recent window become a line such as `[read src/app.py: 412 lines elided]`. This needs no model call.
3. **Summarize.** If still above 60% of the limit, the model summarizes the older part under fixed headings: goal, constraints, done, in progress, decisions, next steps, files touched. A later compaction updates the existing summary.

```text
reserve = min(max_output_tokens, 16384, context_window / 4)
usable  = context_window - reserve
trigger = context > usable
recent  = min(20000, usable / 3)
```

For a 32,768-token local model, usable context is at least 24,576 tokens and the recent window about 8,000.

- **Elision happens in one batch.** Changing old messages invalidates the prompt cache, so doing it a little each turn would cost more than it saves.
- **Thinking blocks are dropped when history is edited.** Elision and summarizing both trigger rule 9 in [03](03-agent.md#rules). This is another reason to do them rarely.
- **Tool calls and results stay together** on the same side of any cut.
- **Size estimate:** the last reported usage plus characters divided by four for anything newer. Characters run low for code and JSON in some tokenizers, so the manager learns the ratio of the server's count to the character guess (from 1 to 3) and scales what it expects elision and summaries to leave. Elision that leaves more than 60% of the limit is followed by a summary, so the conversation is not shortened again a turn or two later.
- **A failed or cut-off summary is discarded.** The original messages stay.

## Permissions

There are three modes. **Guarded** is the default: ordinary work runs, and Sheru asks before what is hard to undo. **Ask** is the strict mode: only what clearly just reads runs without asking. **Full** (`--yolo`) allows everything, for work you will not watch in a project you can restore, and for containers. Choose with `permissions = "guarded"`, `"ask"` or `"full"` in the user's `config.toml`, `SHERU_PERMISSIONS`, `--yolo`, or `/permissions` in a chat, which can also leave full mode. A project's own file cannot set it.

Pi has no permission system: it runs everything and leaves safety to containers. Sheru's earlier default was the strict mode, and on real tasks it asked about nearly every command, so people answered without reading. Guarded keeps a small set of questions that matter, so each one gets read.

| Action | Guarded (default) | Ask |
|---|---|---|
| Read inside the project | Allow | Allow |
| Read outside the project | Allow | Ask |
| Read a file that may hold secrets: `.env`, keys, `~/.ssh`, `~/.aws`, Sheru's `auth.json` | Ask | Ask if outside |
| Write or edit inside the project | Allow | Allow |
| Write inside `.git/` or `.sheru/` | Ask: these can cause code to run later | Ask |
| Write outside the project | Ask | Ask |
| Shell command on the read-only list | Allow | Allow |
| Other shell commands: tests, builds, scripts, `git add`, `git commit`, `mkdir`, `mv`, `sed -i` | Allow, unless a rule below applies | Ask |
| Deleting: `rm`, `rmdir`, `dd`, `find -delete`, `shred`; changing owners or modes: `chmod`, `chown`; stopping programs: `kill`, `pkill` | Ask | Ask |
| Installing or removing packages: `pip install`, `uv add`, `npm install`, `cargo install`, and so on; `brew`, `apt` and other system package managers; `npx` and `uvx`, which download and run a package | Ask | Ask |
| The network: `curl` and `wget` (except to localhost, reading the values of options such as `-w` and `-o` as values, not addresses), `ssh`, `scp`, `rsync`, `nc` | Ask | Ask |
| `sudo`, `su`; system changes: `crontab`, `launchctl`, `systemctl`, `osascript`, `defaults` | Ask | Ask |
| git that can lose or publish work: `push`, `reset --hard`, `checkout -- …`, `restore`, `clean`, `rebase`, `branch -D`, `stash drop`, `commit --amend`, `config`, `git -c` | Ask | Ask |
| A command whose parts cannot be checked: `$(…)`, backticks, `eval`, or one that does not parse | Ask | Ask |
| MCP tool call | Ask | Ask |

- **Every part of a command is checked**, whether joined by `|`, `&&`, `||`, `;`, `&` or a new line. So are the commands that wrappers run (`env`, `timeout`, `nohup`, `xargs`), `sh -c '…'` strings, and `find -exec`. Redirection targets are checked as writes: `> out.txt` is fine, `> ~/.zshrc` asks. The program's name is what counts, so `/bin/rm` is `rm`.
- **The list errs towards asking less.** A guarded command can still do harm: `python script.py` runs whatever the script says, and `mv` can overwrite a file. The rules catch what a model does by mistake, not what a hostile one hides. The code is in `guard.py`.
- **Paths** are resolved, including symlinks, before checking.
- **The read-only list** (used by both modes) covers commands such as `ls`, `cat`, `head`, `wc`, `rg`, `grep`, `pwd`, `git status`, `git log` and `git diff`. Commands may be joined with `|` or `&&` if every part qualifies. Redirection, substitution, background jobs, path arguments outside the project, and known unsafe options (such as `rg --pre` or `git diff --output`) all ask. If a command cannot be parsed, Sheru asks.
- **"Always" lasts for the session** and covers a program, not one command line: approving `python -m pytest -q` also allows `python -m pytest -x tests/`, but not `python -c …`. The program is the first word (`pytest`, `make`), the subcommand for tools such as `git`, `npm` and `uv` (`git add`), the module or script for Python (`python -m pytest`, `python run.py`), and what a runner runs (`uv run pytest`, `npx tsc`). It covers only arguments inside the project, so `rm build` does not allow `rm ~/x`. Commands that run whatever they are given (`sh`, `sudo`, `xargs`, `env`, `python -c`), ones that use shell features, and writes to protected folders are remembered only as the exact command or file. For an MCP tool, it covers every call of that tool. The prompt says what "always" will cover. That is the strict mode's rule; guarded mode's is wider, below.
- **"Always" in guarded mode** covers the program with any arguments, since only risky parts ask there: approving `npx vite --port 5199 > /tmp/vite.log` also allows `cd .. && npx vite build --outDir /tmp/dist`. Before, a path outside the project, such as a log in `/tmp`, made "always" cover only that exact command line, so a model testing a web app was asked again at every small change. Three things stay narrow. A part that deletes or moves files outside the project (`rm -rf /tmp/profile`, `cp x ~/Desktop`), or that runs whatever it is given (`sudo`, `sh -c`, `curl` to another host), is remembered exactly, but counts inside any command, so `cd .. && rm -rf /tmp/profile` matches it. A redirection that writes outside the project is remembered for that one file.
- **Harmless redirections are ignored:** `2>&1` and `>/dev/null` (also `2>` and `&>`) only merge or discard output, so `pytest 2>&1 | tail` is checked as `pytest | tail`.
- **Prompts appear one at a time,** even when tool calls run in parallel.
- **Full mode** (`--yolo`, `permissions = "full"` or `/permissions full`) allows everything, and shows a warning before each prompt.
- **No one to ask means no.** Print and JSON modes deny anything that would ask, in either mode.

> **This is a guardrail, not a sandbox.** An approved command runs with all your user permissions, and approving `pytest` runs whatever the project's tests contain. For untrusted code, use a container.

### Project trust

A cloned repository can contain instructions and configuration written by someone else. Project MCP servers, agent definitions and skills load only after you trust the folder. Trust is stored in your user folder and asked again when those files change. `AGENTS.md` loads without trust because it is only text, but it cannot loosen permissions.

## Sessions

Sessions live in one SQLite file, `~/.local/share/sheru/sessions.db`, readable only by you.

```sql
CREATE TABLE sessions (
    id          TEXT PRIMARY KEY,
    cwd         TEXT NOT NULL,
    title       TEXT,
    created_at  TEXT NOT NULL,
    head_id     TEXT,               -- current end of the conversation
    parent_session_id TEXT          -- set for subagents
);

CREATE TABLE entries (
    id          TEXT PRIMARY KEY,
    session_id  TEXT NOT NULL REFERENCES sessions(id),
    parent_id   TEXT REFERENCES entries(id),
    kind        TEXT NOT NULL,      -- message | compaction | usage | model_change
    data        TEXT NOT NULL,      -- JSON
    created_at  TEXT NOT NULL
);
```

- **Entries are only added, never changed.** The conversation is the path from `head_id` back to the start.
- **Branching** moves `head_id` to an earlier entry. The old branch remains.
- **Compaction** adds an entry with the replacement messages, so the original history is still available.
- **After a crash,** tool calls without results get a synthetic "interrupted" result when the session loads.
- Sessions can contain secrets that tools printed. `sheru sessions delete` removes one.
- **Every run is saved,** chat and print mode alike, as it happens: each message is an entry, and each compaction an entry holding the replacement messages. `SHERU_SESSIONS` names another file, as tests do.

## Skills

A skill is a folder with a `SKILL.md` file: a name and description at the top, instructions below. Locations are `~/.config/sheru/skills/` and `.sheru/skills/`.

Only the name, description and path go in the prompt. The model uses `read` to load a skill when a task matches, so there is no skill tool. Skill folders in the lists above may be read without asking.

## Memory

- **`AGENTS.md`** in the project, plus an optional user-wide one. You maintain these.
- **`.sheru/notes.md`** for facts worth keeping between sessions. The model changes it with `edit`, which asks because it is under `.sheru/`. The prompt includes the path and at most the first 100 lines.

There is no automatic extraction or vector search in v1. Notes are off by default until [evals](08-evals.md) show a benefit.

## Acceptance tests

- Each tool: normal use, missing file, binary file, long output, unusual text encodings.
- `read` returns each image format as an image, refuses an image over 5 MB, and tells a model without image input that it cannot see the file.
- `edit` rejects zero matches, several matches and stale files.
- Permissions: a table of at least 60 commands and paths with expected decisions, including symlink escapes, `..`, substitution, redirection and unparseable input.
- Compaction: thousands of random transcripts never separate a call from its result, and the result fits the limit.
- A session killed mid-tool loads and continues.
- The token budget test passes with every feature off, and with each one on.
