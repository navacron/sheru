# Proposal 04: an everyday chat

**Status:** built on 2026-12-29, on branch `feat/everyday-chat`.

## Why

Sheru matches Pi on success (proposal 03), but it is harder to use every day. A comparison with Pi 1.12.0's docs found the gaps are in the chat, not the agent. Four of them cost the most:

1. **The prompt is a plain line.** It has no history, no Tab completion, and no multi-line input. A pasted stack trace is sent as one message per line.
2. **Sessions are handled only from the command line.** To switch tasks, you quit and run `sheru -r ID`.
3. **You cannot run a command yourself.** Pi's `!git status` shows the output and gives it to the model.
4. **Thinking cannot be turned down.** Pi has `/thinking`. A local Qwen that thinks less is faster, and fills the output limit less often, which ended many runs in proposal 03.

None of them touches the agent loop, the prompt or the tools, so the eval results stay valid.

## What

### 1. The prompt

Python's own `readline` module, so there is no new dependency. On macOS and Linux it is libedit or GNU readline, and both were tested in the reading thread that queues messages typed during a run.

- **Editing:** arrow keys, Ctrl+A and Ctrl+E, and the rest.
- **History:** Up and Down. History is kept across chats in `~/.local/share/sheru/history`, with mode 0600. Only chat messages are kept, never approval answers or keys typed in `/setup`.
- **Tab** completes commands after `/` and paths after `@`.
- **Multi-line input:**
  - Lines that arrive together, as a paste does, become one message. They are found by timing: a line within 30 ms of the last was pasted. Asking the terminal whether more input waits would also work, but on macOS it makes the terminal show the rest of a paste twice.
  - A line ending in `\` continues on the next line.

### 2. Sessions in the chat

| Command | Does |
|---|---|
| `/new` | Start a new session in this folder; the old one stays saved |
| `/resume` | List this folder's recent sessions |
| `/resume ID` | Switch to one |
| `/name TEXT` | Name the session, so lists show it |
| `/session` | Show its id, name, message count and usage |

### 3. `!` commands

- `!git status` runs the command in the project folder and shows its output. The command and its output, cut to the context cap, are sent with your next message.
- `!!git status` runs the command but gives the model nothing.

You typed the command yourself, so it does not ask first, just as your own terminal would not.

### 4. `/thinking`

| Command | Does |
|---|---|
| `/thinking` | Show the current setting |
| `/thinking off`, `low`, `medium` or `high` | Change it |
| `/thinking default` | Send nothing, and let the server decide |

Each provider gets the setting in its own form, through the model's `extra_body`:

| Provider | Sent | Accepts |
|---|---|---|
| Local server (vLLM, llama.cpp, `mlx_lm.server`) | `chat_template_kwargs.enable_thinking` | On or off |
| Anthropic | `output_config.effort` | `low` to `high`; Claude models cannot turn thinking off |
| OpenAI | `reasoning_effort` | `low` to `high` |
| OpenRouter | `reasoning.effort` | `low` to `high` |

A change alters the request, so the next request misses the prompt cache once. It lasts for the chat. `thinking = "off"` in a model's config section sets it for every chat with that model.

## Not now

These come later, if they are wanted:

- `/copy` and `/export`.
- Prompt templates.
- Extensions and an RPC mode.
- Themes and keybindings.
- A full-screen editor, such as one built with prompt_toolkit: it would need a new dependency and a different way of drawing output.

## Checks

- Offline tests for each command, for paste joining and continuation lines, and for history that leaves out approval answers.
- Each provider's thinking mapping is checked against the request it builds.
- By hand, on `qwen-local`: editing, history across two chats, Tab, a pasted traceback, `/new` and `/resume`, `!` and `!!`, and `/thinking off`, which must still give a working answer.

**Checked by hand on `qwen-local`, 2026-12-29,** in a real terminal session driven through a pseudo-terminal:
- **Tab** completed `/th` to `/thinking`.
- **A pasted three-line traceback** was shown once and sent as one message. A line typed after it was queued as the next message.
- **A line ending in `\`** joined the next one.
- **Up** recalled the earlier message and sent it again.
- **`!cat calc.py`** showed the file, and its output went with the next message. The model named the bug, though it still listed the folder first.
- **`/name` and `/session`** worked as expected.
- **`/new`, `/resume` and `!!`** were checked by the offline tests only.
- **`/thinking off`:** on this server, `enable_thinking: false` dropped the reasoning entirely. A one-line question took 16 output tokens instead of 67.

