# 10. Setup, sign-in and the advisor

Two features that belong together. A new user should get from `sheru` to a working chat without editing a file, with any of the usual ways of reaching a model. And a user who has two models, a cheap one that does the work and a capable one that costs more, should be able to use both in one session, the cheap one asking the capable one for advice when it needs it.

Status: built on 2026-12-26, on branch `m5-setup-advisor`; not yet measured ([roadmap](09-roadmap.md)). With an advisor configured, its prompt lines and tool definition add 138 tokens to every request (70 + 68, `o200k_base`); without one, nothing. Decided on 2026-12-26: the advisor is the hybrid approach M5 builds. Others, such as routing hard turns to the capable model, may follow once the advisor is measured.

## Ways to reach a model

| Choice in setup | How Sheru reaches it | What is stored |
|---|---|---|
| **Local server** | `OpenAICompatProvider` at a found or typed address | The address |
| **OpenRouter** | `OpenAICompatProvider` at `https://openrouter.ai/api/v1` | An API key: pasted, or made by signing in in the browser |
| **Anthropic, API key** | `AnthropicProvider` | The key |
| **Anthropic, Console sign-in** | `AnthropicProvider` with no key: the `anthropic` SDK finds the token that `ant auth login` stored | Nothing; the `ant` CLI keeps and renews the token |
| **OpenAI, API key** | `OpenAICompatProvider` at `https://api.openai.com/v1` | The key |
| **Claude Pro or Max subscription** | Not offered; see below | |
| **ChatGPT or Codex subscription** | Not offered until OpenAI's terms allow it; see below | |

**Local servers are found, not typed.** Setup and `/model` try the built-in presets (`ollama` at port 11434, `lmstudio` at 1234, `mlx` at 8080, and `llama` at 8000, which `llama-server` and vLLM use), with a 1-second timeout each. It lists the models each server reports from `/v1/models`. A server it cannot find can be typed in.

**OpenRouter sign-in** uses OpenRouter's documented OAuth flow with PKCE: Sheru opens the browser, listens on a loopback port for the code, and exchanges it for an ordinary API key, which is stored like a pasted one. Pi does the same in `ai/src/auth/oauth/openrouter.ts`.

**Anthropic Console sign-in** is Anthropic's own method for running code on your computer without a key ([Authentication](https://platform.claude.com/docs/en/manage-claude/authentication#sign-in-with-the-cli)). It bills the Console workspace you choose, like a key. Setup offers it when the `ant` command exists, and tells you to run `ant auth login` itself rather than doing it for you, so that Sheru never handles that token. If `ANTHROPIC_API_KEY` is set, the SDK uses the key instead.

### Subscriptions

**A Claude Pro or Max subscription is not offered.** Anthropic's Agent SDK documentation says: "Unless previously approved, Anthropic does not allow third party developers to offer claude.ai login or rate limits for their products, including agents built on the Claude Agent SDK." Pi offers this sign-in by sending Claude Code's own OAuth client ID, stored in its source in base64, and Claude Code's scopes, so the server sees Claude Code. Sheru does not present itself as another product. If Anthropic approves a way for third-party tools to use subscriptions, this row changes.

**A ChatGPT or Codex subscription is not offered yet.** OpenAI documents signing in with ChatGPT in its own Codex clients, and API keys for everything else. Pi signs in with the Codex CLI's client ID, which again presents Pi as another product. No OpenAI statement found on 2026-12-26 says whether a third-party tool may do this. Sheru adds it only with OpenAI's written permission, or a published policy, linked from here.

**These rows do not affect parity.** The comparison with Pi runs both harnesses on the same model, reached with an API key ([08](08-evals.md)), so how a user signs in never enters a result. Every other way Pi reaches a model that matters here, local servers, OpenRouter with browser sign-in, Anthropic and OpenAI keys, is in the table above. Asked on 2026-12-26 to copy Pi's subscription sign-ins for parity; declined, for the reasons above.

## Where settings live

Settings and secrets are kept apart, as Pi keeps `settings.json` apart from `auth.json`. A config file gets copied into dotfile repositories and pasted into bug reports; a key must not go with it.

```toml
# ~/.config/sheru/config.toml: no secrets
model = "local/qwen-local"

[providers.local]
kind = "openai-compat"
base_url = "http://localhost:8000/v1"

[providers.openrouter]
kind = "openai-compat"
base_url = "https://openrouter.ai/api/v1"
paid = true

[advisor]
model = "anthropic/claude-opus-5-5"
max_calls = 6                # per message you send
max_output_tokens = 6000     # a long reply; a short one is at most 2,000
```

```json
// ~/.config/sheru/auth.json: mode 0600, in a folder of mode 0700
{
  "openrouter": {"type": "api_key", "key": "sk-or-..."},
  "anthropic": {"type": "api_key", "key": "$ANTHROPIC_API_KEY"},
  "openai": {"type": "api_key", "key": "!security find-generic-password -ws sheru-openai"}
}
```

- **A key is stored three ways,** as in Pi's `resolve-config-value.ts`: the key itself, `$NAME` for an environment variable, or `!command`, whose output is the key, for the macOS keychain or a password manager. Setup asks which. It suggests the keychain on macOS and writes the key itself only if you choose that.
- **Order:** an environment variable named in the provider's `api_key_env` comes first, then `auth.json`. So the evals, which pass keys by environment, work as before.
- **Writes are safe:** to a temporary file in the same folder, then renamed, with the mode set at creation. Sheru refuses to read `auth.json` if other users can read it, and says how to fix it, as `ssh` does.
- **Never shown:** keys stay out of sessions, logs, errors, `--json` events and `doctor` output. `sheru auth list` shows each provider with `key set`, `from $NAME`, `from a command` or `signed in`, and never shows any part of a key.
- **The project file cannot touch any of this.** `.sheru/config.toml` still may not set providers, keys or `[advisor]`: a repository must not be able to send your conversation to a model of its choosing.

## First run

`sheru` with no user config, in a terminal, starts setup. It runs only then: afterwards `/login`, `/model` and `/advisor` change the same settings ([below](#more-than-one-provider)), so there is one way to do each thing, and setup is built from their pieces. `/setup` in a chat, and `sheru setup`, only say so. Print and JSON modes never start it: with nothing configured they exit with code 2 and a message saying to run `sheru` once in a terminal, or to set the environment variables. Evals therefore never see it.

1. **Where is your model?** Local server, OpenRouter, Anthropic, OpenAI. Each line says what it costs: `local, free`, `paid per token`.
2. **Sign in or paste a key,** for paid choices, and choose how to store it.
3. **Choose a model.** For a hosted provider the first choice is its whole list, as `/model` shows it; OpenRouter also suggests `~anthropic/claude-opus-latest` and `~openai/gpt-astra-latest`, names that always go to the newest model of their family, and any name can be typed. For a local model, Sheru asks for the context window when the server does not report it. When the server says the model accepts images (`vision: true`, or `image` among its `input_modalities`), setup writes `image_input = true` for it.
4. **Check it** with `sheru doctor`'s first three checks. A paid provider is checked only after you agree, since checking costs a little.
5. **Add an advisor?** Optional, and explained in one paragraph: what it is, that it costs the advisor model's price per call, and that it reads the parts of the conversation, and the project files, that the working model sends. Choosing one repeats steps 1 to 4 for the advisor.
6. **Write** `config.toml` and `auth.json`, and print both paths.

Other settings in the file are kept, and the old file is kept beside the new one as `config.toml.bak`. An advisor on a second local server is saved as provider `local-advisor`, so it does not replace the working model's server.

`/advisor` shows the advisor, turns it on or off for this session, changes its model, or with `remove` takes it out of `config.toml`; the limits you set, such as `max_calls`, stay for an advisor added later.

## More than one provider

Setup chooses one model, but you can reach models from any number of providers at once, as with Pi's `/login`. Keys are stored per provider in `auth.json`, so adding one never replaces another.

- **`/login`** adds a provider without changing the model in use: OpenRouter (with browser sign-in), Anthropic (a key, or `ant auth login`), OpenAI, or a server at an address. A server is saved as `[providers.NAME]` in `config.toml`, marked paid unless its address is on this computer, with `api_key_env` and a stored key if it needs one. An address already known, yours or a built-in preset's, written with or without a trailing slash, or as `127.0.0.1` for `localhost`, is not saved again: Sheru says which name it has. Either way, `/login` then lists that provider's models, switches to the one chosen and asks whether to make it the default; Enter keeps the model in use. `/logout NAME` removes a stored key; a key in the environment still works. `sheru auth login` does the same outside a chat.
- **`/model`** with no name asks every reachable provider what it offers, at once, and lists the models grouped by provider: servers you added first, then local servers, then hosted ones. A hosted provider is asked only if it has a key, or for Anthropic a sign-in; a local server that does not answer within a second is left out without a word. Each provider's own order is kept, which for OpenRouter and Anthropic is newest first. OpenAI's models that cannot chat, such as embeddings and image models, are left out by name, and so are OpenRouter's `:batch` copies. A list longer than 20 starts from the providers, with how many models each has: a number opens one provider's list. Words search every provider at once, in any order, a slash counting as a space, so `openrouter claude` or `openrouter/claude` finds `openrouter/anthropic/claude-opus-5.5`. Lists come in pages of 20, with `+` and `-` to move; a search that finds nothing stays where you were. A number chooses, and so does a whole name or a search that finds only one model; Enter keeps the current model. The chosen model is used at once, and Sheru asks whether to make it the default for new sessions.
- **`/advisor`** with no argument shows the advisor and the same list. A chosen advisor replaces the current one at once; if there was none, saving it makes it join at the next session.
- **Context length** comes from the provider where it says so: OpenRouter's `context_length`, Anthropic's `max_input_tokens`, a local server's `max_model_len` or `context_length`. Your own `[models."NAME"]` settings win over it. Saving a choice writes the reported length to `config.toml` unless you had set one.
- **Setup** offers the same list for OpenRouter and Anthropic, as "Choose from every model it offers", next to its few suggestions.

Nothing is cached: the list is fetched each time it opens, which takes about a second. Pi also reads a model catalogue from its website, and cycles through chosen models with Ctrl+P; Sheru does neither yet.

## The advisor

A second model, offered to the working model as a tool. The working model decides when to call it, as with any tool. This is the idea behind Anthropic's [advisor tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/advisor-tool), which pairs a cheaper "executor" with a more capable "advisor". Anthropic's version runs on its servers and works only between Claude models. Sheru's runs in the client, so any pair works: a local Qwen doing the work and Claude or a model on OpenRouter advising, or Haiku advised by Opus.

```python
class AdvisorArgs(BaseModel):
    """Arguments of the `advisor` tool."""

    question: str = Field("", description="What you want advice on.")
    files: list[str] = Field(default_factory=list, description="Files to send, as they are now.")
    history: Literal["all", "recent", "none"] = Field(
        "all", description="How much of this conversation to send."
    )
    reply: Literal["short", "long"] = Field("short", description="long for a plan or a review.")
```

**The working model chooses what to send.** Nothing is added behind its back, not even `AGENTS.md`: the prompt lines say the advisor sees only what is sent, and suggest when to call it (to plan before writing code, sending the task's brief; to review code once it runs, sending those files; when stuck; and before finishing, against the requirements). One tool then serves a plan, a code review and a final check.

**What happens on a call:**

1. **History.** `all` renders the conversation as a transcript, with the same `transcript()` that compaction uses ([04](04-coding.md#context)), each message cut to 16,000 characters: the task, every tool call and result, and the model's text so far. Thinking is left out. If it does not fit the advisor's window, the start, with the task, and the newest part are kept. `recent` keeps the same two ends within 24,000 characters; `none` sends no conversation.
2. **Files.** Each file named is read from disk as it is now, up to 60,000 characters, with the files together at most two thirds of the room. Only files in the project that `read` would open without asking: one outside it, or that may hold secrets such as `.env`, is left out, and so is one that is missing or does not fit. The answer ends with what was left out and why.
3. **Request.** One request to the advisor model: a short fixed system prompt, then the history, the files and the question, with the length asked for. No tools, so the advisor can only advise; it cannot act.
4. **Answer.** `short` is capped at 2,000 tokens, `long` at `max_output_tokens`, 6,000 by default; thinking models spend part of it thinking. The answer is the tool's result, and the working model goes on.

**Rules:**

- **Limited calls.** At most `max_calls` per message you send, 6 by default, since a whole task is often one message; after that the tool answers that the limit was reached, and the model continues alone. Anthropic's guidance finds most of the value in an early call, after the first look around, and a final call before declaring a hard task done.
- **Cost is visible.** Advisor usage is counted apart from the working model's, priced at the advisor's rates, and shown in the footer, in `/context` and in the `--json` result, as subagent usage is ([05](05-subagents-and-mcp.md)).
- **Only when configured.** With no `[advisor]`, the tool and its prompt lines are absent, so the fixed prompt is unchanged. With one, the tool description and a short instruction on when to call it are added, measured in tokens like every other fixed part. `SHERU_ADVISOR=0` turns it off, for ablations.
- **Asked once.** When the advisor is with another provider than the working model, such as a local working model and a hosted advisor, the first call in a session asks you to confirm that parts of the conversation, and project files the model chooses, may be sent there. A `y` covers the session; a `n` refuses that call and takes the tool and its prompt lines away for the rest of the session, so the model does not try again. `/advisor on` offers it again, and asks again at its first call. `confirm = true` or `false` in `[advisor]` overrides the default. Print mode has no one to ask, so there an advisor that would ask is left out, with a warning; evals set `SHERU_ADVISOR_CONFIRM=0`.
- **Same prefix.** The advisor's system prompt and the start of its transcript stay the same between calls in a session, so its prompt cache keeps working.
- **No nesting.** The advisor gets no tools, and subagents get no `advisor` tool in v1.

**Anthropic's server-side version** (`advisor_20260301`, in beta) may be used later, when both models are Claude models and form a valid pair: it saves a round trip, and Anthropic tunes when the model calls it. It is a switch to measure, not the default: some pairs return the advice encrypted, so Sheru could not show or count it, and the client-side tool is the one the chapter teaches.

### How it fits with subagents

The advisor is a narrow form of the subagent in [05](05-subagents-and-mcp.md): another model call with its own context, whose answer comes back as one tool result. It differs in three ways: it reads the parent's conversation instead of starting empty, it has no tools, and it uses a different model. Building it first gives M6's `task` tool the parts it needs: a second provider in one session, usage counted per model, and a capped answer.

## Measuring it

The advisor is a cost traded for success, so it gets an ablation before it is recommended ([08](08-evals.md)):

- **004a, local working model:** tier 1, `qwen-local` alone against `qwen-local` with an advisor. The advisor is paid, so this run needs your approval of a spending limit, with an estimate first.
- **004b, hosted:** Haiku alone against Haiku with an Opus advisor, on the tier 2b tasks, also paid. Pi has no advisor, so this is reported as a Sheru setting, never as part of the parity comparison, which runs one model for both harnesses.
- **Reported:** success, tokens of each model, total cost, calls per attempt, and from transcripts, when the model called the advisor and whether it followed the advice.

## Acceptance tests

- With no config, chat mode starts setup and print mode exits with code 2 and says how to set one up.
- Setup finds a fake local server on a preset port and lists its models.
- `auth.json` is written with mode 0600, never readable by others for an instant, and refused if its mode is wider.
- A key given as `$NAME` or `!command` is resolved when used and never written out resolved.
- No key appears in sessions, logs, `--json` events, errors or `sheru auth list`, checked with a known fake key.
- An environment variable wins over `auth.json`.
- A project `.sheru/config.toml` that sets `[advisor]` or a key is refused with a warning.
- With an advisor, a scripted working model's `advisor` call sends the transcript to the advisor provider with no tools, and the capped answer comes back as the result.
- The fourth call in one message is refused without a request to the advisor.
- Advisor usage is reported apart from the working model's.
- With no `[advisor]`, or with `SHERU_ADVISOR=0`, requests are byte-identical to today's.
