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

- **Chapters:** short, runnable lessons. Each adds one idea to an agent, starting from a loop with a single tool, until you could have written Sheru yourself. Seventeen of eighteen are written, including one on measuring an agent.
- **Packages:** the full agent, in four layers. It works with local models as well as hosted ones, asks before risky actions, and keeps its fixed prompt and tool definitions to about 510 tokens.

Sheru is first a teaching project, then a useful tool. "Useful" has a measured meaning here: with the same model and tasks, it should solve about as many tasks as [Pi](https://github.com/earendil-works/pi), a mature coding agent, using no more tokens.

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
uv run sheru                                      # the same commands, run from the checkout
uv tool install --editable packages/sheru-cli     # a sheru command that runs this checkout
```

Setup finds local servers by itself, and keeps keys in `~/.config/sheru/auth.json`, apart from the settings. Without setup, `SHERU_BASE_URL` names a local server, and `--model anthropic/claude-haiku-5-5` a hosted model. From a checkout, run Sheru in another project with `uv run --project /path/to/sheru sheru`, or install it with `--editable` as above. Models and servers can be set in `~/.config/sheru/config.toml` ([format](docs/specs/06-cli.md#configuration)).

**Images:** in a chat, drop a screenshot on the terminal or type `/paste`, and the model sees it. The agent's `read` tool also returns image files. Claude models accept images. For a local model, `sheru doctor` checks whether it can see them, and `image_input = true` turns them on.

## What works today

| | |
|---|---|
| **Chat, print and JSON modes** | Streamed answers, tool lines, diffs, and a token and cost footer. `-p` for scripts, `--json` for one event per line |
| **Four core tools** | `read`, `write`, `edit` and `bash`. Edits are atomic, keep line endings, and refuse stale files |
| **Permissions** | Ordinary work runs. Sheru asks before deleting, installing, the network, `sudo`, `git push` and the like, writes outside the project or to `.git/`, and files holding secrets. `permissions = "ask"` asks about anything that does not just read; `--yolo` is for sandboxes |
| **Local and hosted models** | Anthropic, and any OpenAI-compatible server. `sheru doctor` checks tool calling, context size, caching and image input |
| **Images** | From `read`, dropped files and the clipboard, for models that accept them |
| **Long work** | Results capped to the window, old results elided, then summarized; sessions resumed with `-c`, branched with `/tree`; skills and notes |
| **Setup and keys** | The first chat asks for a model: a local server, OpenRouter (with browser sign-in), Anthropic or OpenAI. `/setup` in a chat changes the model or only the advisor. `sheru auth` manages keys |
| **Subagents** | With `--subagents` or `/subagents on`, the model can hand a task to a fresh agent: `explore` only reads, so a search of thirty files comes back as one paragraph; `worker` makes a self-contained change. Off by default until measured |
| **MCP servers** | With `--mcp` or `/mcp on`, servers in `~/.config/sheru/mcp.json`, over stdio or HTTP, reached through one `mcp` tool: the model searches, reads a tool's arguments, then calls it. A 100-tool server costs no more per request than a 5-tool one. Calls ask first unless you `allow` the tool. API keys go in headers; `sheru mcp login NAME` signs in with OAuth. Images and other files a tool returns are saved in `.sheru/mcp-output/`. Off by default, to keep local models' prompts short |
| **A plan the model keeps** | With `--todo` or `/todo on`, a `todo` tool: the model keeps a checklist for work with several steps, shown in the chat, and sees it again every few steps. 123 tokens a request; off by default after [ablation 006](evals/ablations/006-todo.md): no gain on Qwen, and more tokens |
| **An advisor** | A stronger model the working model may ask for advice, such as a local Qwen advised by Claude. `--advisor provider/name`, or `[advisor]` in the config |

**Coming next:** milestone 7, proof: harder local tasks for tuning ([proposal 03](docs/proposals/03-tier-1b.md)), then the full Terminal-Bench comparison with Pi. See the [roadmap](docs/specs/09-roadmap.md#status).

## Learn by building

The chapters build an agent one idea at a time. Each is a single file that runs on its own, with a README, a diagram and offline tests. Nothing beyond basic Python is assumed: Pydantic and `async` are taught where they first appear.

| # | Chapter | The idea |
|---|---|---|
| 1 | [The loop](chapters/01_loop/README.md) | A model, one `bash` tool and a `while` loop make an agent |
| 2 | [Four tools](chapters/02_tools/README.md) | Adding a tool means adding a function and a schema; errors are results |
| 3 | [Streaming and events](chapters/03_events/README.md) | The loop reports; the screen listens |
| 4 | [Providers and local models](chapters/04_providers/README.md) | One message format, many vendors, shown with text and images |
| 5 | [Hooks and permissions](chapters/05_hooks/README.md) | Change behavior around the loop, not inside it |
| 6 | [Typed messages](chapters/06_types/README.md) | Check data where it enters; save and resume a conversation |
| 7 | [Streaming from real servers](chapters/07_streaming/README.md) | Collect a stream in one place, and survive each server's habits |
| 8 | [Async](chapters/08_async/README.md) | Run calls together, stop cleanly, and answer every call |
| 9 | [Know your model](chapters/09_models/README.md) | Write down what you know about a model, then measure it |
| 10 | [Measuring an agent](chapters/10_evals/README.md) | Hidden tests, several attempts, and an interval decide, not a few tries by hand |
| 11 | [The context budget](chapters/11_context_budget/README.md) | Count tokens, cap output, keep the prefix stable |
| 12 | [Compaction](chapters/12_compaction/README.md) | Elide first, summarize second, never split a call from its result |
| 13 | [Sessions](chapters/13_sessions/README.md) | An append-only tree gives resume, crash repair and branching |
| 14 | [Skills and memory](chapters/14_skills/README.md) | List knowledge cheaply; load it when needed |
| 15 | [Two models](chapters/15_two_models/README.md) | A stronger model as a tool the working model calls |

<p align="center">
  <img src="chapters/01_loop/images/loop.svg" alt="The agent loop: the prompt goes to the model; if it asks for a tool, your code runs it and appends the result, then asks again; otherwise its text is the answer" width="640">
</p>

Chapters 1 to 5 build a usable agent. Chapters 6 to 9 give it the shape of the real code, so that the [tour of the packages](docs/codebase.md) makes sense, with recipes for adding a tool, a hook or a model setting. Chapter 10 shows how to measure an agent, with background on benchmarks and how Sheru's evals are run. Chapters 11 to 14 cover the context budget, compaction, sessions, skills and memory. Chapter 15 pairs two models: a stronger one advises the one doing the work. Chapter 16 hands work to subagents with a fresh context, and chapter 17 reaches other programs' tools through MCP. Chapter 18, on ablations, is written with the milestone that builds it.

## How it is built

<p align="center">
  <img src="docs/images/layers.svg" alt="Four layers: sheru-cli on sheru-coding on sheru-agent on sheru-ai" width="680">
</p>

- **The loop names no feature.** Permissions and output caps are hooks around it, so any feature can be removed by not registering it.
- **The loop is short:** it is under 300 lines.
- **Vendor SDKs stay in `sheru-ai`.** The other layers see one message format.
- **The fixed prompt and core tools fit in 1,500 tokens.** They are about 510 today, or 523 when the model can see images, and a test fails if they pass the limit.

## Results so far

Each comparison uses the same model, tasks and limits for both harnesses, with [published fairness rules](docs/specs/08-evals.md#fairness-rules). Pi version 1.12.0 ran with its defaults.

| Run | Sheru | Pi | Sheru's tokens per solved task |
|---|---|---|---|
| 13 local tasks × 3 attempts, Qwen on a laptop | 39 / 39 | 38 / 39 | 0.67 × Pi |
| 8 Terminal-Bench tasks × 1, Claude Haiku 5.5 | 6 / 8 | 6 / 8 | 0.71 × Pi |
| 29 Terminal-Bench tasks × 3, Claude Haiku 5.5 | 67 / 87 | 63 / 87 | 0.62 × Pi |

These are early numbers. The local tasks are small, and eight Terminal-Bench tasks cannot tell two harnesses apart. The larger run puts Sheru 4.6 points ahead, with a 95% interval from 3.4 behind to 12.6 ahead: about equal, with fewer tokens. That is one model on 29 tasks, so it is not a claim of parity, which waits for a final run on new tasks. It also found a weakness in Sheru, which kills background processes when a command ends, now [being measured](evals/ablations/002-background-processes.md). The [reports](evals/reports) include every transcript and how each failure was classified.

## Documentation

| Read | For |
|---|---|
| [Architecture](docs/specs/01-architecture.md) | Start here: layers, data flow, requirements |
| [sheru-ai](docs/specs/02-ai.md) | Messages, providers, local models, images |
| [sheru-agent](docs/specs/03-agent.md) | The loop, events and hooks |
| [sheru-coding](docs/specs/04-coding.md) | Tools, permissions, context, sessions, skills, memory |
| [Subagents and MCP](docs/specs/05-subagents-and-mcp.md) | Delegation and external tools at low token cost |
| [Setup and advisor](docs/specs/10-setup-and-advisor.md) | First run, keys and sign-in; a cheap and a capable model together |
| [sheru-cli](docs/specs/06-cli.md) | Commands, configuration, output modes |
| [Tour of the packages](docs/codebase.md) | How the chapters map to the code, and how to add a feature |
| [Ledger](evals/ledger.md) and [ablations](evals/ablations/README.md) | Every eval run in one table, and what each feature costs and changes |
| [Outreach](docs/outreach.md) | The planned blog posts and video, and their rules |
| [Chapters](docs/specs/07-chapters.md) | The learning path, and how chapters are written |
| [Evals](docs/specs/08-evals.md) | Benchmarks, fairness rules, spending limits |
| [Roadmap](docs/specs/09-roadmap.md) | Build order, status and exit criteria |
| [Installable Sheru](docs/proposals/02-installable-sheru.md) | Proposed: a one-command install, releases and PyPI, and how installing a Python program works |
| [Research](docs/research.md) and [references](docs/references.md) | The evidence behind these choices, and the repositories studied |

## Credits

Sheru learns from [learn-claude-code](https://github.com/shareAI-lab/learn-claude-code), which teaches one mechanism at a time, and from [Pi](https://github.com/earendil-works/pi), for layering and economy. Both are MIT licensed. Sheru's text and code are written from scratch.

## License

[MIT](LICENSE).
