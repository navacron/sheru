# Proposal 07: OpenAI's Responses API

**Status:** built, 2026-12-31. Offline tests only; the paid check waits for approval.

## The question

Can one session move between local Qwen, Claude and OpenAI's models with `/model`, as Pi allows? Sheru already does this with local models, Claude and OpenRouter. With OpenAI it works only for models that still call tools through Chat Completions, the API Sheru uses for every OpenAI-compatible server.

## Why Chat Completions is not enough

OpenAI's documentation, read on 2026-12-31:

- **Codex models:** "available in the Responses API only". Chat Completions is listed as "Not supported" on the gpt-5.1-codex model page. That model is now shut down, but its successors follow the same pattern.
- **Reasoning with tools:** "Starting with GPT-5.4, Chat Completions does not support tool calling with `reasoning_effort` values other than `none`." And: "Chat Completions does not support function calling with GPT-6 Astra or GPT-6.1 Sol."

A coding agent needs tool calls, so for current OpenAI models it needs the Responses API. Pi has a provider for it, `openai-responses.ts`, beside its Chat Completions one.

## What changes

A new provider in `sheru-ai`, `openai_responses.py`, beside `openai_compat.py`. It turns Sheru's messages into Responses items and its stream back into Sheru's events. Nothing above `sheru-ai` changes. The agent loop, tools, sessions and `/model` already work through the `Provider` protocol.

| Sheru | Chat Completions (now) | Responses |
|---|---|---|
| System prompt | `system` message | `instructions` |
| Tools | `{type, function: {name, …}}` | flat: `{type: "function", name, description, parameters}` |
| A tool call | `tool_calls` on the assistant message | a `function_call` item: `call_id`, `name`, `arguments` |
| A tool result | `tool` message | a `function_call_output` item: `call_id`, `output` |
| Thinking | `reasoning_content`, readable | a `reasoning` item, with `encrypted_content` |
| Output limit | `max_tokens` | `max_output_tokens` |
| Thinking level | `reasoning_effort` | `reasoning: {effort}` |
| Usage | `prompt_tokens_details.cached_tokens` | `input_tokens_details.cached_tokens`, `output_tokens_details.reasoning_tokens` |

**Stream events** (the ones Pi handles): `response.output_text.delta`, `response.function_call_arguments.delta` and `.done`, `response.reasoning_summary_text.delta`, `response.output_item.done`, `response.completed`, `response.incomplete`, `response.failed`, `error`.

### Thinking, the part that matters

Proposal 06 showed what dropping thinking costs: the model stops planning. With Responses the thinking is not readable text. It is an encrypted `reasoning` item.

- Send `store: false`, as Pi does. OpenAI then keeps nothing between requests, and every request carries the whole conversation, as with every other provider in Sheru. Sessions stay in Sheru's own files, and `/fork`, `/model` and compaction keep working.
- Keep each `reasoning` item from `response.output_item.done`, which has the complete `encrypted_content`, in a `ThinkingBlock`: the encrypted form in `signature` and any summary in `text`, as the Anthropic provider already does with Claude's signed thinking.
- Send it back before the `function_call` items it came with. OpenAI's guide: "pass back the reasoning items returned with the function calls along with the tool outputs. This lets the model continue reasoning after a tool call."
- Only to the model that wrote it, the rule of #20.
- Do not change earlier history. The guide warns that "changes to the history preceding a reasoning item can cause the API to drop that reasoning". Sheru already keeps history append-only, and removes thinking after compaction.

### Configuration

- The built-in `openai` provider gets `kind = "openai-responses"`. Other OpenAI-compatible servers, local ones and OpenRouter keep Chat Completions.
- `/thinking low|medium|high` maps to `reasoning.effort`. Thinking style `openai` in `thinking.py` gains that form.
- A user who wants Chat Completions for an old model can set `kind = "openai-compat"` in their provider section.

## What is left out

- **Signing in with a ChatGPT plan.** Pi and opencode offer it through the Codex backend. OpenAI has published no terms that allow third-party tools to use it, so Sheru keeps API keys only, as decided before.
- **`previous_response_id`,** OpenAI keeping the conversation. It would save upload, but sessions would depend on OpenAI's storage, and forks and edits would break. Pi does not use it either.
- **OpenAI's built-in tools,** such as web search. Sheru's tools stay its own.

## Cost and checks

- **Offline tests,** as for the other providers: a recorded stream for each event type, a tool call and its result, reasoning items kept and sent back, a cut-off reply, usage with cached tokens, and errors.
- **One paid check, with your approval of the limit:** a short task, then `/model` from local Qwen to an OpenAI model and back in one session. About 20 requests with a small model, well under $1.
- **No benchmark run.** Evals keep using the local model; a paid tier waits for M7's final comparison.

## Size

About the size of the Anthropic provider: 250–300 lines, with its tests. No new chapter: [chapter 4](../../chapters/04_providers/README.md) already teaches two providers behind one interface. Its README gains a note on why OpenAI needed a third.
