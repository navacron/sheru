# 07. Chapters

Eighteen lessons that build an agent one idea at a time, until the reader could have written Sheru, and measure it. A reader needs basic Python and a local model, and no API key. Anything beyond basic Python, such as Pydantic, `async` or `Protocol`, is explained where it first appears.

## How chapters relate to the packages

Each chapter is **one file that runs on its own**. It does not import the Sheru packages, so you can read it from top to bottom. Code is repeated between chapters on purpose. Each README ends with "Where this lives in production", which links to the matching package code and explains what the real version adds and why.

## Folder contents

```text
chapters/11_context_budget/
├── README.md        the lesson
├── agent.py         complete and runnable
└── test_agent.py    offline, using a scripted fake model
```

Each README has the same sections:

1. **Problem:** what goes wrong with the previous chapter's agent
2. **Idea:** the fix, with one diagram
3. **Code:** only what is new, explained in steps
4. **Try it:** three prompts and what to look for
5. **Token cost:** what this chapter adds to each request, measured
6. **Exercises:** two or three small changes to make
7. **Where this lives in production**

## The path

| # | Chapter | New idea | Production home |
|---|---|---|---|
| 0 | Before you start | Messages, tokens, the context window and tool calls, with no code | none |
| 1 | The loop | A model, one `bash` tool and a `while` loop make an agent | `sheru_agent/loop.py` |
| 2 | Four tools | Adding a tool means adding a function and a schema; errors are results. Introduces Pydantic | `sheru_coding/files.py`, `sheru_coding/shell.py`, `sheru_agent/tools.py` |
| 3 | Streaming and events | The loop reports; the screen listens | `sheru_agent/events.py`, `sheru_cli/render.py` |
| 4 | Providers and local models | One message format, many vendors | `sheru_ai/` |
| 5 | Hooks and permissions | Change behavior around the loop, not inside it | `sheru_agent/hooks.py`, `sheru_coding/permissions.py` |
| 6 | Typed messages | Check data where it enters; save and resume a conversation | `sheru_ai/types.py`, `sheru_agent/events.py` |
| 7 | Streaming from real servers | Collect a stream in one place, and survive each server's habits | `sheru_ai/openai_compat.py`, `sheru_ai/anthropic_provider.py` |
| 8 | Async | Run calls together, stop cleanly, and answer every call | `sheru_agent/loop.py`, `sheru_coding/shell.py` |
| 9 | Know your model | Write down what you know about a model, then measure it | `sheru_ai/local.py`, `sheru_cli/config.py`, `sheru_cli/doctor.py` |
| 10 | Measuring an agent | Hidden tests, several attempts, and an interval decide, not a few tries by hand | `evals/` |
| 11 | The context budget | Count tokens, cap output, keep the prefix stable | `sheru_coding/context.py` |
| 12 | Compaction | Elide first, summarize second, never split a call from its result | `sheru_coding/context.py` |
| 13 | Sessions | An append-only tree gives resume and branching | `sheru_coding/sessions.py` |
| 14 | Skills and memory | List knowledge cheaply; load it when needed | `sheru_coding/skills.py`, `sheru_coding/prompt.py` |
| 15 | Two models | A capable model can be a tool the cheap one calls | `sheru_coding/advisor.py`, `sheru_cli/first_run.py`, `sheru_cli/auth.py` |
| 16 | Subagents | A fresh context is the feature | `sheru_coding/subagents.py` |
| 17 | MCP | One tool can stand in for a hundred | `sheru_coding/mcp.py` |
| 18 | Assembly and ablations | Put it together, then measure whether each part helps, with chapter 10's bench | `sheru_coding/agent.py`, `evals/ablations/` |

The path has five parts, the same as in the [chapters index](../../chapters/README.md):

- **Chapters 0 to 5: a working agent.** Chapter 0 explains the words the rest use, for readers new to language models. Each later chapter adds one mechanism to a small loop.
- **Chapters 6 to 9: the shape of the real code.** Typed messages, streaming from real servers, async, and model profiles are what make the packages look different from chapter 5. After chapter 9, a reader can open any package file and recognize what it does, and the [tour of the packages](../codebase.md) shows how to add a feature.
- **Chapter 10: measuring.** How to tell whether a change helped, with background on benchmarks, and how Sheru's own evals are run. It comes before the features that cost tokens, so each of them can be measured.
- **Chapters 11 to 14: long work.** They make the agent last beyond one context window and one session.
- **Chapters 15 to 18: more than one agent, and more than its own tools.** An advisor model, subagents, MCP, and then ablations of all of it. Chapter 15's README also shows where keys are kept and why not in the config file.

Chapters 6 to 9 build on each other, each starting from the previous chapter's code. Their `agent.py` grows to about 630 lines in chapter 9, because each keeps the earlier features rather than leaving them out: the point is to arrive at the packages' shape. Chapter 10's file is `bench.py`, not an agent: it runs chapter 9's agent as a command, the way Harbor runs Sheru, so it stays short. Chapters 11 to 14 build on each other the same way, starting from chapter 9's agent without its `check` command, which stays in chapter 9. Their `agent.py` grows from about 640 lines to about 1,050 in chapter 14; each README shows only what is new.

## Rules

- **Size:** `agent.py` is at most 150 lines in chapter 1 and 600 in chapter 18, not counting blank lines and comments. If a chapter needs more, it is teaching two ideas.
- **One new idea.** The difference from the previous chapter should be readable in one sitting. If an earlier feature is not needed for the lesson, leave it out and say so.
- **Dependencies:** `openai` and `pydantic`, plus `rich` from chapter 3, `anthropic` from chapter 4, `tiktoken` from chapter 11 and `mcp` in chapter 17.
- **Nothing assumed beyond basic Python.** Nothing about language models either: chapter 0 explains messages, tokens, the context window and tool calls, and its glossary names the chapter where each later term first appears. A library or language feature is explained, with real output, in the first chapter that uses it: Pydantic basics in chapter 2, labelled unions and saving in chapter 6, extra fields in chapter 7, `async` in chapter 8, settings classes in chapter 9, and bootstrap intervals in chapter 10. `Protocol`, generics and `@dataclass` are explained in chapter 6's production section, where the packages first need them.
- **Same settings everywhere:** `SHERU_BASE_URL`, `SHERU_MODEL` and `SHERU_API_KEY`, defaulting to a local server.
- **Honest numbers.** Token costs in READMEs come from a script in the repo, not from estimates.
- **Safety note.** Chapters 1 to 4 run commands without asking. Each says so at the top, and by default works in a temporary folder. From chapter 5 on, every chapter keeps chapter 5's permissions.

## Images in chapter 4

Chapter 4 uses images to show its idea, because there the two vendors really differ. With `SHERU_IMAGES=1` its agent gets a `look` tool for PNG files, and `ToolResult` gets an `images` field. Anthropic accepts an image inside a tool result. OpenAI-style APIs do not, so that adapter sends the image in a user message after the turn's tool results. The loop does not change. Chapters 1 to 3 do not change.

## Diagrams

Each chapter's main diagram is an SVG file in its `images/` folder, linked from the README with alt text that says what it shows.

- **Panel:** each is drawn on a white panel with rounded corners, so it reads the same on light and dark pages.
- **Accessibility:** each has a `<title>` and `<desc>` for screen readers.
- **Colours** follow one key:
  - blue: the model and what goes to it
  - yellow: the part the chapter adds
  - grey: everything else
  - red: refusals and errors
  - green: answers
- **Size:** at most 760 pixels wide, so it fits a README without scaling.
- **Text art** stays only where it shows data, such as streamed JSON in chapter 3.

## Acceptance tests

- Every chapter test passes offline.
- Line limits hold.
- Links to production code resolve once that code exists.
- Before release, each "Try it" section is run on the recommended local model, and the result is recorded.
- Someone who did not write the chapter follows it from a clean checkout.
