# 06. sheru-cli

A thin layer that turns events into terminal output and keystrokes into prompts. It contains no agent logic.

## Commands

| Command | Purpose |
|---|---|
| `sheru` | Start a chat in the current folder |
| `sheru "fix the failing test"` | Start with a first message |
| `sheru -p "..."` | Print mode: run once, write only the final answer to stdout |
| `sheru --json -p "..."` | Write one JSON event per line |
| `sheru -c`, `sheru --resume ID` | Continue the latest session in this folder, or a given one. Both work with `-p` |
| `sheru sessions list\|show\|delete` | Manage sessions |
| `sheru auth list\|login\|logout` | Keys in `auth.json`. `login PROVIDER` asks for the key unshown, or takes `--env NAME`, `--command CMD`, or `--browser` for OpenRouter |
| `sheru models` | List configured models |
| `sheru doctor` | Check the endpoint, context size and tool calling |
| `sheru mcp list` | Show the servers in `mcp.json`, start each one and count its tools (`--no-check` only lists them) |
| `sheru mcp login NAME`, `sheru mcp logout NAME` | Sign in to an MCP server in the browser (OAuth), or forget the sign-in |

Common options: `--model provider/name`, `--advisor provider/name`, `--no-advisor`, `--yolo`, `--subagents`, `--mcp`/`--no-mcp`, `--todo`/`--no-todo`, `--no-skills`, `--no-notes`, `--max-turns N`. The `--no-*` options are also how evals run ablations. `--subagents` (or `SHERU_SUBAGENTS=1`, or `subagents = true` in the user's `config.toml`) gives the model the `task` tool ([05](05-subagents-and-mcp.md#subagents)); it is off until the M6 ablation decides. In a chat, a task's steps show under its tool line, one dim line each, and the footer adds what tasks used, apart from the agent's own tokens. In `--json`, the result's `usage` includes the children's tokens, and `subagents` gives them apart. A task's own session is linked to its parent: `sessions list` and `-c` skip it, `sessions show` names it, and deleting the parent deletes it. `--mcp` (or `SHERU_MCP_ON=1`, or `mcp = true` in the user's `config.toml`) uses the servers in `mcp.json` ([05](05-subagents-and-mcp.md#mcp)); `--no-mcp` wins over the rest. In a chat, `/mcp` lists the servers and their sign-in state, `/mcp on` and `/mcp off` change it for the session, and `/mcp login NAME` signs in.

## In a chat

| Input | Effect |
|---|---|
| `/help`, `/quit` | Help, exit. Leaving a chat that has messages, by `/quit`, `/exit`, Ctrl+D or Ctrl+C twice, prints `Continue later with: sheru -r ID` |
| `/paste` | Attach the clipboard's image to the next message |
| A full path or `@path` to an image | Attaches it to the message. Dropping a file on most terminals types its full path |
| `/new` | Start a new session in this folder. The old one stays saved |
| `/resume`, `/resume ID` | List this folder's recent sessions; switch to one. The start of an id is enough. A session from another folder works, with a warning that its paths may not fit |
| `/name TEXT` | Name the session. A session is otherwise named by its first message |
| `/session` | The session's id, name, message count and usage |
| `/fork`, `/fork N` | List your messages; start a new session holding the conversation from before message N, and show that message to edit and send again. The old session is unchanged |
| `/clone` | Start a new session holding a copy of this one |
| `/copy` | Copy the last answer: `pbcopy`, `clip.exe` in WSL, `wl-copy` or `xclip`; otherwise the terminal's OSC 52 sequence |
| `/export [PATH]` | Write the session as Markdown, or HTML for a path ending in `.html`: messages, answers, and tool calls with the first 12 lines of each result. The default is `sheru-ID.md` here. It holds every command and result, so read it before sharing |
| `/later TEXT` | Send TEXT when the current task finishes, as a new message; a line typed while working goes in at the next turn instead |
| `/NAME [ARGS]` | A prompt template ([below](#prompt-templates)) |
| `/thinking`, `/thinking LEVEL`, `/thinking budget N` | Show or change how much the model thinks, for this chat: `off` or `on` on a local server, `low`, `medium` or `high` on a hosted one, or `default`, which sends nothing. On a local server, `budget N` caps it at N tokens a reply ([below](#thinking)) |
| `!CMD`, `!!CMD` | Run a command yourself, in the project folder, without asking. With `!` its command and output, cut to the result cap, go with your next message; `!!` only shows them. It gets no keyboard input |
| `/model`, `/model NAME` | Change the model and keep the conversation. With no name, list every model you can reach ([10](10-setup-and-advisor.md#more-than-one-provider)), narrowed by typing part of a name, then offer to make the chosen one the default. Warns that the prompt cache restarts, and when the new model is paid |
| `/login`, `/logout [NAME]` | Add a provider (OpenRouter, Anthropic, OpenAI, or a server at an address) without changing the model; remove a stored key. Its models then appear in `/model` |
| `/subagents`, `/subagents on\|off` | Show whether the `task` tool is on and what tasks used; add or remove it for this session. The tool list changes, so the next request starts a new prompt cache |
| `/mcp`, `/mcp on\|off`, `/mcp login\|logout NAME` | List the MCP servers and their sign-in state; add or remove the `mcp` tool and the servers' prompt lines for this session; sign in to a server in the browser |
| `/todo`, `/todo on\|off` | Show the model's plan; add or remove the `todo` tool for this session. Off by default, as [ablation 006](../../evals/ablations/006-todo.md) decided; `--todo`, `SHERU_TODO=1` or `todo = true` in the user's `config.toml` turns it on, and `SHERU_TODO=0` or `--no-todo` wins |
| `/setup` | Says where setup's choices went: `/login`, `/model` and `/advisor`. Setup itself runs only in a chat with nothing configured, before it opens ([10](10-setup-and-advisor.md#first-run))
| `/advisor`, `/advisor off\|on\|NAME\|remove` | Show the advisor and its calls and cost, and list models to choose it from; turn it off or on for this session; switch its model; remove it from `config.toml`. Off takes the `advisor` tool and its prompt lines away, so the model is never offered a tool it may not use; on brings them back. Either way the next request starts a new prompt cache, as with `/mcp` |
| `/compact [focus]` | Summarize now, all but the most recent part. The focus tells the summarizer what to keep |
| `/tree`, `/tree N` | List your messages; continue from just before message N. The old branch is kept |
| `/usage` | Tokens and cost, by turn and subagent |
| `/context` | What is using the context window now |
| Enter while working | Queue a message for the next turn. Only on a terminal: piped input is read a line at a time, between runs. Commands, and `!` commands, typed while working wait for the prompt |
| Up, Down, Tab | Recall earlier messages; complete commands after `/` and paths after `@` |
| A pasted block, or a line ending in `\` | One message. Lines that arrive within 30 ms of each other were pasted. A paste is sent when you press Enter after it: copied text often ends without a newline, and its last line would otherwise be left on the terminal to join the next thing typed |
| Ctrl+C | Stop the current run. Press again at an empty prompt to exit |

**Attaching images.** A terminal sends a program text only, so it cannot paste a picture. Two ways round that:

- **Dropped files:** most terminals type a dropped file's full path, quoted or with backslashes before spaces. Sheru attaches words in the message that are full paths (`/…`, `~/…`) or `@path`s to PNG, JPEG, GIF or WebP files. A bare file name such as `shot.png` is not attached, because it is often just a mention. A message may start with a dropped path; only known command names are commands.
- **`/paste`:** reads the clipboard with the system's own tool: `osascript` on macOS, `wl-paste` or `xclip` on Linux.

Each attachment prints one line, such as `Attached shot.png (120 KB)`, or why it was not attached. The 5 MB limit of `read` applies. If the model cannot see images, nothing is attached, and Sheru says how to turn on `image_input` if the model can. Print and JSON modes never attach: in them a path in the prompt stays text, and the model reads the file with `read` if it needs to. This also keeps eval runs unchanged.

Ctrl+V needs a line editor that can watch keys, which `input()` cannot do. It may come with a full-screen UI.

**Line editing.** On a terminal, Python's own `readline` gives the prompt its keys: libedit on macOS, GNU readline on Linux. Nothing more is installed.
- **History:** kept between chats in `~/.local/share/sheru/history` (or `SHERU_HISTORY`), with mode 0600. It holds one-line chat messages only, never an approval answer or a key typed in setup or `/login`.
- **Pastes are found by timing,** not by asking the terminal whether more input waits: on macOS asking makes the terminal show the rest of a paste twice.
- **Windows outside WSL:** no `readline`, so plain lines.

### Prompt templates

Each Markdown file in `~/.config/sheru/prompts/` (or `SHERU_USER_PROMPTS`) is a command named after it: `review.md` is `/review`. The project's `.sheru/prompts/` is read in a trusted folder only, and its templates replace the user's of the same name; folder trust covers them, so a change asks again. A `description:` in frontmatter, or else the first line, is shown in `/help`.

| In the template | Becomes |
|---|---|
| `$1` to `$9` | One argument |
| `$@`, `$ARGUMENTS` | All the arguments |
| `${1:-default}`, `${@:-default}` | The same, or the default when missing |

Arguments are split as a shell would, so `/review "error handling"` is one argument; a quote left open is kept as text. A template without placeholders gets its arguments after a blank line. A template named like a built-in command is skipped, with a warning when the chat opens.

### Thinking

`/thinking` and `thinking = "off"` in a `[models."provider/name"]` section set the same thing. It goes in the model's `extra_body`, in the form the provider understands:

| Provider | Sent | Levels |
|---|---|---|
| A local server | `chat_template_kwargs.enable_thinking` | `off`, `on`: chat templates such as Qwen's have no levels |
| Anthropic | `output_config.effort` | `low`, `medium`, `high`: Claude models cannot turn thinking off |
| OpenAI, or another paid OpenAI-compatible provider | `reasoning_effort` | `low`, `medium`, `high` |
| OpenRouter | `reasoning.effort` | `low`, `medium`, `high` |

`default` takes the setting out, and sends nothing. A change alters the request, so the next one misses the prompt cache once. `/model` switches to the new model's own setting. Evals never set it, so their requests are unchanged.

**A budget.** On a local server, `/thinking budget N`, or `thinking_budget = N` in the model's section, caps the thinking in each reply at N tokens. It is sent as `thinking_token_budget`, the name vLLM-style servers and Pi use; a server that does not know it ignores it. A reply holds the thinking and the tool call, so the budget must be below `max_output_tokens`. Without one, a long think can fill the reply and leave no room for the call: about 3% of replies in tier 1b. A request that asks for a shorter reply, such as a summary or the advisor's, cuts the budget to three quarters of its own limit. It is not a guarantee. A model stopped at the budget may go on reasoning in its answer. `/thinking budget off` removes it.

`/context` is also a teaching tool. It shows the sizes of the system prompt, tool definitions, project instructions, conversation and tool results.

## Display

- Streamed Markdown for answers; dimmed, collapsible text for thinking.
- One line per tool call, such as `edit src/app.py (+4 −1)`, with a short preview. Edits show a colored diff.
- Footer: model, context used, input, cached and output tokens, cost.
- Unknown cost shows as `cost unknown`, not `$0.00`. Local models show `local`.
- Approval prompts show the full command and the reason, with `y` (once), `a` (always this session, when offered, naming what it covers, such as `python -m pytest` in this project) and `n`. The default is `n`.
- A chat opens with a small lion cub, Sheru's mascot ([`docs/images/sheru.png`](../images/sheru.png)) drawn as pixel art, beside the version, the model, the folder and the permission mode ([04](04-coding.md#permissions)). Without colour (`NO_COLOR`, or a terminal without it) only the text is shown. The prompt is `>`. `/permissions` lists the three modes, `guarded`, `ask` and `full`, marks the current one, and switches to the one chosen by number or name, for the session (Enter keeps it; `/permissions full` switches at once). It also lists what was always allowed. `--yolo` starts in full mode, which `/permissions` can leave; `permissions = "full"` in `config.toml` sets it for every session.
- Control characters in model and tool output are removed, so output cannot rewrite the screen.
- With `NO_COLOR` or no terminal, output is plain text.

## Configuration

```toml
# ~/.config/sheru/config.toml
model = "ollama/my-model"

[providers.ollama]
kind = "openai-compat"
base_url = "http://localhost:11434/v1"

[providers.openrouter]
kind = "openai-compat"
base_url = "https://openrouter.ai/api/v1"
api_key_env = "OPENROUTER_API_KEY"

[providers.openai]                 # built in; shown for its kind
kind = "openai-responses"         # OpenAI's models call tools only through this API
api_key_env = "OPENAI_API_KEY"

[models."ollama/my-model"]
context_window = 32768
max_output_tokens = 4096
max_parallel_requests = 1
thinking = "off"                  # or "on"; low, medium or high on hosted models
thinking_budget = 3000            # local servers: at most this much thinking a reply
```

Setup, sign-in, `auth.json` and `[advisor]` are in [10](10-setup-and-advisor.md). Keys are never in this file.

Order of precedence: command options, environment variables, project file (`.sheru/config.toml`), user file, defaults. The project file is read only in trusted folders and cannot set provider addresses, key names, the advisor or permissions. Otherwise a repository could send your key to another server. It may set only `model` and, under `[models."provider/name"]`, `context_window`, `max_output_tokens`, `max_parallel_requests`, `image_input`, `extra_body`, `thinking` and `thinking_budget`; not prices, so it cannot hide what a run costs. Other keys are ignored with a warning.

Folder trust covers the project's skills (`.sheru/skills`) and this file together. A chat asks once; print mode never asks, and loads neither until the folder is trusted. Trust ends when any of those files changes. Trusted folders are listed, with a hash of those files, in `~/.config/sheru/trusted.json`.

## Machine-readable output

`--json` writes the events defined in [03](03-agent.md#events), one per line, followed by a final `result` line with the answer, end reason, turn count and total usage. Logs and errors go to stderr. Evals depend on this format, so changes to it are listed in the changelog.

| Exit code | Meaning |
|---|---|
| 0 | Finished normally |
| 1 | Provider or internal error |
| 2 | Bad options or configuration |
| 3 | Stopped at the turn limit or the output limit |
| 130 | Cancelled |

## `sheru doctor`

Runs these checks in order and says how to fix each failure:

1. The endpoint responds and the model exists.
2. A plain request returns text.
3. A request with one tool returns a real tool call, 5 times out of 5.
4. The context is as large as configured.
5. A repeated prompt is faster or reports cached tokens (information only).
6. A request with a small image is answered correctly (information only). If it is, and the profile says the model is text only, `doctor` says how to turn on `image_input`.

It asks before using a paid provider.

## Acceptance tests

- Print mode writes only the answer to stdout.
- Every JSON line parses, and the last is `result`.
- Each exit code is produced by a matching scenario.
- Denied actions in print mode do not hang.
- A project configuration file cannot change a provider address.
- Snapshot tests cover the main displays using `FakeProvider`.
- Proposal 05: `/later`; `/fork N` and `/clone` leave the original session unchanged; `/export` in both formats; `/copy` with a system tool and with OSC 52; templates with arguments, defaults, quoting, trust and a clash with a command; the turn-limit message.
- The everyday chat: a paste and a continued line are one message, and a paste waits for Enter, which brings its unfinished last line; an answer the advisor's question does not know is sent as a message and the question asked again; history keeps messages and not approval answers, in an owner-only file; Tab completes commands and `@paths`; `!` output goes with the next message and `!!` output does not; `/new`, `/resume`, `/name` and `/session`; `/thinking` reaches the request in each provider's form.
- Attachments: dropped paths with spaces and quotes, `@path`, a bare name that is not attached, a model without image input, `/paste`, and a message that starts with a path.
