# 9. Know your model

## Problem

A hosted model is a known quantity: its context size, output limit and price are on a web page. A local model is not. The same model behaves differently depending on the server, its version and its settings, and the failures are silent:

- **The server drops the start of the conversation.** Many servers keep a smaller context than the model allows, unless told otherwise. When a conversation grows past it, the oldest part, often the system prompt and your request, is dropped without an error. The agent starts acting strangely.
- **Tool calls fail some of the time.** One call in five comes back as plain text, or with arguments as a string instead of a number. That depends on the model, its chat template and the server.
- **The output limit is too small**, so long files are cut off, or too large for the context.
- **Settings differ by server.** Turning off a model's thinking, for example, is a different field on each server.

Until now the agent assumed all of this. It sent no output limit, and had no idea how much context it had.

## Idea

Write down what you know about the model in one place, a profile. Check the profile's settings when they are read, and measure the model and server before trusting them.

![model.toml is checked into a Profile, which sets every request; the check command measures tool calls, context and speed, and tells you what to change in model.toml](images/models.svg)

This chapter builds on [chapter 8](../08_async/README.md). The new parts are `Profile`, the three checks, and one warning in the loop.

## Code

**1. `Profile` is a Pydantic class with limits.** `Field(32_768, ge=1024)` means "32,768 if not set, and at least 1,024". The defaults are cautious guesses for a local model.

```python
class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    context_window: int = Field(32_768, ge=1024)
    max_output_tokens: int = Field(4_096, ge=16)
    extra_body: dict[str, Any] = {}
```

**2. A misspelled setting is an error.** By default, Pydantic ignores fields it does not know. `model_config = ConfigDict(extra="forbid")` changes that for this class. `context_windw = 65536` in the file then stops the program with `Extra inputs are not permitted`, instead of being silently ignored. `model_config` is how a Pydantic class sets options for itself. It is not a field.

**3. `model.toml` holds the settings.** TOML is a simple settings format, and Python reads it with `tomllib`. `load_profile` reads the file and validates it, with the model's name added:

```toml
context_window = 65536
max_output_tokens = 8192

[extra_body]
chat_template_kwargs = { enable_thinking = false }   # for example, Qwen 3 on vLLM or llama.cpp
```

**4. Every request uses the profile.** `ask` sends `max_tokens` and `extra_body` from it. `extra_body` is the `openai` library's way to send fields that are not part of OpenAI's format. It is how server-specific settings reach the server, without the program knowing what they mean.

**5. The loop warns when the context is nearly full.** After each reply, the server's own count of input tokens is compared with `context_window`. At 80%, the agent says so. It cannot yet do anything about it. Compaction, in a later chapter, will.

**6. `check` measures three things.**

- **Tool calls:** the same request five times, with an `add` tool. Five out of five, or the model is not ready for agent work. A model that gets four right fails one step in five of a long task.
- **Context:** a code word, then filler up to 75% of `context_window`, then "what was the code word?". If the answer lacks the word, or the server reports far fewer tokens than were sent, the server cut the start.
- **Speed and cache:** the same long prompt twice. A server that caches the start of prompts answers the second time faster, and may say how many tokens it reused. This matters because every turn of an agent repeats the whole conversation.

On the qwen-local server used while writing this chapter, the result was:

```text
Checking qwen-local, context_window 32,768
  ok   Tool calls: 5 of 5 correct
  ok   Context: 20,551 tokens kept, with the start intact
  ok   Speed and cache: 2.8s, then 0.9s (2,048 tokens reported cached); about 52 output tokens a second
```

The filler is about 24,500 tokens by the chapter's estimate, and the server counted 20,551. The estimate assumes about six tokens per repeat of the filler phrase, and every tokenizer differs. So the check only requires half: a server that cuts usually cuts to its own much smaller default, such as 4,096.

## Try it

Start a model server first ([setup](../README.md#setup)). This agent works in the folder you start it from:

```bash
REPO=$PWD                       # run this line in the repository
mkdir -p /tmp/sheru-9 && cd /tmp/sheru-9
uv run --project "$REPO" "$REPO/chapters/09_models/agent.py" check
```

1. Run `check` as above. If the context check fails, raise your server's context length (for Ollama, `OLLAMA_CONTEXT_LENGTH=32768 ollama serve`), and run it again.
2. Write `context_window = 131072` to `model.toml`, if your server keeps less, and run `check` again. The context check should now fail: the profile claims more than the server keeps.
3. Write `context_windw = 32768` to `model.toml` and start the agent. Read the error.

## Token cost

339 tokens per request, as before. The profile changes the request's settings, not its content. `check` uses a few tens of thousands of tokens, once.

## Exercises

1. Add `temperature: float | None = None` to `Profile`, with limits of 0 and 2, and send it when it is set. Agents usually do better with a low temperature. Measure that with `check`.
2. Add a fourth check: does the model's reply stop when asked for one word, or does it run on? Some chat templates leave the stop token out.
3. Watch `input_tokens` from one reply to the next. It should only grow. If it falls while the conversation grew, the server dropped something. Make the loop say so.

## Where this lives in production

[`ModelProfile`](../../packages/sheru-ai/src/sheru_ai/types.py) in `sheru_ai/types.py` holds the same settings and more: `max_parallel_requests`, `image_input`, and prices for `cost()`. Its docstring sums up this chapter: "Server quirks belong here, not in code."

[`sheru_ai/local.py`](../../packages/sheru-ai/src/sheru_ai/local.py) has `local_profile`, the cautious defaults for a model nothing is known about. It also has the addresses of Ollama, LM Studio and `mlx_lm.server`, so `--model ollama/qwen3` works without one.

[`sheru_cli/config.py`](../../packages/sheru-cli/src/sheru_cli/config.py) builds the profile. Command options win, then environment variables, then `~/.config/sheru/config.toml`, then `KNOWN_MODELS` and the defaults. In the config file, a model's settings go in a table named after it:

```toml
[models."local/qwen-local"]
context_window = 65536
image_input = true
```

[`sheru_cli/doctor.py`](../../packages/sheru-cli/src/sheru_cli/doctor.py) is `check` grown up, as `sheru doctor`: it also checks that the server lists the model and returns plain text, and whether the model can see images. It skips the context check for paid models, because filling a large window costs real money.

Next: The context budget (planned). Until then, the [tour of the packages](../../docs/codebase.md) shows how chapters 1 to 9 fit together in the real code, and how to add a feature to it.
