<p align="center">
  <img src="docs/images/sheru.png" alt="Sheru, a lion cub wearing a glowing AI collar" width="200">
</p>

<h1 align="center">Sheru</h1>

<p align="center">
  <strong>A small coding agent in Python that you can read, learn from and change.</strong>
</p>

<p align="center">
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-3776ab">
  <a href="https://github.com/navacron/sheru/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/navacron/sheru/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <img alt="Status: milestone 6 of 7 done" src="https://img.shields.io/badge/status-milestone%206%20of%207%20done-d4a017">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue">
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="chapters/README.md">Chapters</a> ·
  <a href="#results-so-far">Results</a> ·
  <a href="#documentation">Docs</a> ·
  <a href="docs/specs/09-roadmap.md">Roadmap</a>
</p>

---

Sheru has two halves:

- **Chapters:** short, runnable lessons. Each adds one idea to an agent, from a loop with a single tool to subagents and MCP, until you could have written Sheru yourself. They assume basic Python and nothing about language models.
- **Packages:** the full agent, in four layers. It works with local models as well as hosted ones, asks before risky actions, and keeps its fixed prompt and tool definitions to about 545 tokens.

Sheru is first a teaching project, then a useful tool. "Useful" has a measured meaning here: with the same model and tasks, it should solve about as many tasks as [Pi](https://github.com/earendil-works/pi), a mature coding agent, using no more tokens.

**See it work:** [Sheru's Safari](https://sheru-showcase.vercel.app/) is a 3D browser game built from one brief by Sheru in different modes: a local Qwen alone, Claude, and Qwen advised by Claude, beside Pi with the same models. Each game is playable on the page.

## Install

On macOS, Linux, or Windows inside WSL:

```bash
curl -fsSL https://raw.githubusercontent.com/navacron/sheru/main/install.sh | bash
```

It installs [uv](https://docs.astral.sh/uv/) if you do not have it, then Sheru from the latest version tag (the `main` branch until the first release is tagged), with its own Python. It needs `git`, and it never uses `sudo`, changes your system Python, asks for keys or calls a model. To read it before running it:

```bash
curl -fsSL -o install.sh https://raw.githubusercontent.com/navacron/sheru/main/install.sh
less install.sh
bash install.sh                                   # SHERU_VERSION=v0.1.0 bash install.sh pins a version
```

If you already use uv, the installer does only this:

```bash
uv tool install "git+https://github.com/navacron/sheru#subdirectory=packages/sheru-cli"
```

Then, in the folder of a project you want to work on:

```bash
sheru                                             # the first time, choose a model; then chat here
sheru doctor                                      # can this model run an agent?
sheru -p "explain main.py"                        # run once, print only the answer
```

You need a model: a local server such as Ollama, LM Studio or `mlx_lm.server`, or a key for OpenRouter, Anthropic or OpenAI.

| System | Status |
|---|---|
| macOS (Apple Silicon) | Tested by hand, and by CI after each merge |
| Linux (x86_64) | Tested by CI on every pull request and merge |
| Windows, inside WSL 2 | Should work like Linux; not yet tested |
| Windows, natively | Not supported yet: use WSL 2 (`wsl --install`) |

- **Upgrade:** run the installer again, or `uv tool upgrade sheru-cli`.
- **Uninstall:** `uv tool uninstall sheru-cli`. Your settings, keys and sessions stay in `~/.config/sheru` and `~/.local/share/sheru` until you delete them.
- **`sheru: command not found`:** run `uv tool update-shell` once, then open a new terminal.
- **`git is needed`:** on macOS, `xcode-select --install`; on Linux, install git with your package manager.

Sheru is not on PyPI yet. The `sheru` package on PyPI is an unrelated project; do not install it. How the installer works, and the plan for releases and PyPI, are in [proposal 02](docs/proposals/02-installable-sheru.md).

## Learn from source

To read the code, run the chapters or change Sheru, clone it. You need [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/navacron/sheru.git && cd sheru
uv run pytest                                     # everything offline, no model needed
uv run sheru                                      # Sheru, run from the checkout
uv tool install --editable packages/sheru-cli     # a sheru command that runs this checkout
```

Settings live in `~/.config/sheru/config.toml` ([format](docs/specs/06-cli.md#configuration)), and keys apart from them in `~/.config/sheru/auth.json`.

## What works today

| | |
|---|---|
| **Chat, print and JSON modes** | Streamed answers, tool lines, diffs, and a token and cost footer. `-p` for scripts, `--json` for one event per line |
| **An everyday prompt** | Line editing, history between chats, and Tab completion of commands and `@paths`. A pasted block is one message, sent when you press Enter. `!git status` gives a command's output to the model; `!!` only shows it |
| **Sessions in the chat** | `/new`, `/resume`, `/name` and `/session`, besides `-c` and `-r ID` when starting. `/fork N` and `/clone` try another way without losing this one |
| **Getting work out** | `/copy` the last answer, `/export` the session as Markdown or HTML, and `/later` for a message after the current task |
| **Prompt templates** | Markdown files in `~/.config/sheru/prompts/` become commands: `review.md` is `/review`, with `$1` and `$@` for arguments |
| **How much it thinks** | `/thinking off` or `on` for a local model, `low` to `high` for a hosted one, or `thinking = "off"` in the config. On a local server, `/thinking budget 3000` caps thinking in each reply, leaving room for the tool call |
| **Four core tools** | `read`, `write`, `edit` and `bash`. Edits are atomic, keep line endings, and refuse stale files |
| **Permissions** | Ordinary work runs. Sheru asks before deleting, installing, the network, `sudo`, `git push` and the like, writes outside the project or to `.git/`, and files holding secrets. `a` at a prompt allows that program for the session. `permissions = "ask"` asks about anything that does not just read; `/permissions full`, `permissions = "full"` or `--yolo` lets it run without asking |
| **Local and hosted models** | Anthropic, OpenAI through its Responses API, and any OpenAI-compatible server. `/model` moves a session between them, each model getting back only its own thinking. `sheru doctor` checks tool calling, context size, caching and image input |
| **Images** | From `read`, dropped files and the clipboard, for models that accept them |
| **Long work** | Results capped to the window, with the whole output saved to a file the model can search; old results elided, then summarized, with sizes calibrated by the server's own token count; a reply cut off at the output limit gets a request for the next step instead of ending the run; sessions resumed with `-c`, branched with `/tree`; skills and notes |
| **Setup and keys** | The first chat asks for a model: a local server, OpenRouter (with browser sign-in), Anthropic or OpenAI. After that, `/login` adds more providers, any number of them, and `/model` and `/advisor` list every model they offer, to choose from and save as the default. `sheru auth` manages keys |
| **Subagents** | With `--subagents` or `/subagents on`, the model can hand a task to a fresh agent: `explore` only reads, so a search of thirty files comes back as one paragraph; `worker` makes a self-contained change. Off by default after [ablation 005](evals/ablations/005-subagents.md): Qwen almost never used it |
| **MCP servers** | With `--mcp` or `/mcp on`, the servers in `~/.config/sheru/mcp.json`, local or remote, through one `mcp` tool, so a 100-tool server costs no more per request than a 5-tool one. Calls ask first. `sheru mcp login NAME` signs in to servers that use OAuth. Off by default |
| **A plan the model keeps** | With `--todo` or `/todo on`, a checklist the model keeps for work with several steps. Off by default after [ablation 006](evals/ablations/006-todo.md): no gain on Qwen, and more tokens |
| **An advisor** | A stronger model the working model may ask for a plan, a code review or a final check, sending the files and as much of the conversation as it chooses, such as a local Qwen advised by Claude. `--advisor provider/name`, or `[advisor]` in the config |

**Coming next:** the rest of milestone 7, proof. The harder local tasks of [proposal 03](docs/proposals/03-tier-1b.md) are running and the first fixes from them are in; the lower turn limit is measured on tier 1b, and sending thinking back halved tokens with success level with Pi; next is the full Terminal-Bench comparison with Pi. See the [roadmap](docs/specs/09-roadmap.md#status).

## Learn by building

The [chapters](chapters/README.md) build an agent one idea at a time, in five parts. Each chapter is a single file that runs on its own, with a README, a diagram and offline tests. Read them in order; [chapter 0](chapters/00_basics/README.md) explains messages, tokens and tool calls for anyone new to language models.

| Part | Chapters | What you build |
|---|---|---|
| 1. A working agent | [0](chapters/00_basics/README.md) to [5](chapters/05_hooks/README.md) | A loop, four tools, streaming, two vendors, and permissions |
| 2. The shape of the real code | [6](chapters/06_types/README.md) to [9](chapters/09_models/README.md) | Typed messages, real servers' streams, async, and model profiles |
| 3. Measuring | [10](chapters/10_evals/README.md) | A small benchmark, and how to tell whether a change helped |
| 4. Long work | [11](chapters/11_context_budget/README.md) to [14](chapters/14_skills/README.md) | A context budget, compaction, sessions, skills and memory |
| 5. More than one agent | [15](chapters/15_two_models/README.md) to [17](chapters/17_mcp/README.md) | An advisor model, subagents, and MCP servers |

<p align="center">
  <img src="chapters/01_loop/images/loop.svg" alt="The agent loop: the prompt goes to the model; if it asks for a tool, your code runs it and appends the result, then asks again; otherwise its text is the answer" width="640">
</p>

## How it is built

<p align="center">
  <img src="docs/images/layers.svg" alt="Four layers: sheru-cli on sheru-coding on sheru-agent on sheru-ai" width="680">
</p>

- **The loop names no feature.** Permissions and output caps are hooks around it, so any feature can be removed by not registering it.
- **The loop is short:** it is under 300 lines.
- **Vendor SDKs stay in `sheru-ai`.** The other layers see one message format.
- **The fixed prompt and core tools fit in 1,500 tokens.** They are about 545 today, or 559 when the model can see images, and a test fails if they pass the limit.

## Results so far

Each comparison uses the same model, tasks and limits for both harnesses, with [published fairness rules](docs/specs/08-evals.md#fairness-rules). Pi version 1.12.0 ran with its defaults.

| Run | Sheru | Pi | Sheru's tokens per solved task |
|---|---|---|---|
| 16 local tasks × 3 attempts, Qwen on a laptop | 48 / 48 | 47 / 48 | 1.91 × Pi |
| 8 Terminal-Bench tasks × 1, Claude Haiku 5.5 | 6 / 8 | 6 / 8 | 0.71 × Pi |
| 29 Terminal-Bench tasks × 3, Claude Haiku 5.5 | 67 / 87 | 63 / 87 | 0.62 × Pi |
| 37 hard Terminal-Bench tasks × 1, Qwen, before the fixes below | 15 / 37 | 16 / 37 | 7.29 × Pi |
| The same 37, after them | 14 / 37 | 13 / 37 | 7.82 × Pi |
| 16 local tasks × 1, Qwen, after them | 16 / 16 | 16 / 16 | 0.73 × Pi |
| The 37 hard tasks, at 120 turns | 12 / 37 | 13 / 37 | 6.78 × Pi |
| The 37, sending thinking back | 18 / 37 | 13 / 37 | 3.23 × Pi |
| The 37 again, both on the same night | 16 / 37 | 18 / 37 | 4.05 × Pi |

These are early numbers. On the local tasks, one attempt that ran 100 commands without editing anything used 2.13 million tokens; without it, Sheru used 0.72 × Pi's tokens. Eight Terminal-Bench tasks cannot tell two harnesses apart. The larger run puts Sheru 4.6 points ahead, with a 95% interval from 3.4 behind to 12.6 ahead: about equal, with fewer tokens. That is one model on 29 tasks, so it is not a claim of parity, which waits for a final run on new tasks. On the 37 hard tasks ([tier 1b](docs/proposals/03-tier-1b.md)), Qwen solves about as many with either harness, but Sheru's tokens are far higher. Reading the transcripts and Pi's source found the causes. A reply that filled the output limit with thinking ended the run in both harnesses, and Sheru's low size estimate trimmed the conversation every other turn, losing the prompt cache. Sheru now asks for a step after a cut-off and sizes the conversation by the server's count, which halved its uncached tokens. The ratio stays high for a different reason: Pi ends 17 of its 25 failed runs on a cut-off, after few tokens, while Sheru kept working to its 200-turn limit. On the 11 tasks both solved, Sheru used 2.4 × Pi's tokens, and the same or fewer on 9 of them. The limit is now 120: no solved run has needed more than 100 turns. A night at 120 used 26% fewer tokens and lost no task to the limit ([proposal 05](docs/proposals/05-stop-sooner-and-chat-tools.md)). The largest cause was found by comparing turns with Pi's: Sheru did not send the model's thinking back to the server. Seeing no reasoning in its past turns, Qwen stopped thinking after the first, on 9% of turns against Pi's 72%, and needed far more turns. Sending it back, Sheru solved 18 of the 37 against Pi's 13 from the night before. Run again with both on the same night, Pi solved 18 and Sheru 16. One attempt a task cannot tell them apart: over the two nights Sheru solved 34 of 74 and Pi 31. Tokens per solved attempt fell from 6.8 to between 3.2 and 4.1 × Pi's. On tasks both solved the median task costs 1.1 × Pi's; the totals, 1.2 and 3.1 ×, depend on a few long runs, such as one of 88 turns that wrote its own password tool when `sshpass` would not install ([proposal 06](docs/proposals/06-send-thinking-back.md)).

The [ledger](evals/ledger.md) lists every run, and the [reports](evals/reports) include every transcript and how each failure was classified.

## Documentation

| Read | For |
|---|---|
| [Chapters](chapters/README.md) | Learn how an agent works, by building one |
| [Tour of the packages](docs/codebase.md) | Read or change Sheru itself |
| [Architecture](docs/specs/01-architecture.md) | The design, starting with the four layers |
| [Evals](evals/README.md) and [ablations](evals/ablations/README.md) | How Sheru is measured, and what each feature costs and changes |
| [Roadmap](docs/specs/09-roadmap.md) | What is done and what comes next |

Everything else, in reading order, is in the [documentation index](docs/README.md).

## Credits

Sheru learns from [learn-claude-code](https://github.com/shareAI-lab/learn-claude-code), which teaches one mechanism at a time, and from [Pi](https://github.com/earendil-works/pi), for layering and economy. Both are MIT licensed. Sheru's text and code are written from scratch.

## License

[MIT](LICENSE).
