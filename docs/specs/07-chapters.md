# 07. Chapters

Twelve lessons that build an agent one idea at a time. A reader needs basic Python and a local model, and no API key.

## How chapters relate to the packages

Each chapter is **one file that runs on its own**. It does not import the Sheru packages, so you can read it from top to bottom. Code is repeated between chapters on purpose. Each README ends with "Where this lives in production", which links to the matching package code and explains what the real version adds and why.

## Folder contents

```text
chapters/06_context_budget/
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
| 1 | The loop | A model, one `bash` tool and a `while` loop make an agent | `sheru_agent/loop.py` |
| 2 | Four tools | Adding a tool means adding a function and a schema; errors are results | `sheru_coding/files.py`, `sheru_coding/shell.py` |
| 3 | Streaming and events | The loop reports; the screen listens | `sheru_agent/events.py`, `sheru_cli/` |
| 4 | Providers and local models | One message format, many vendors | `sheru_ai/` |
| 5 | Hooks and permissions | Change behavior around the loop, not inside it | `sheru_agent/hooks.py`, `sheru_coding/permissions.py` |
| 6 | The context budget | Count tokens, cap output, keep the prefix stable | `sheru_coding/context.py` |
| 7 | Compaction | Elide first, summarize second, never split a call from its result | `sheru_coding/context.py` |
| 8 | Sessions | An append-only tree gives resume and branching | `sheru_coding/sessions.py` |
| 9 | Skills and memory | List knowledge cheaply; load it when needed | `sheru_coding/skills.py`, `sheru_coding/prompt.py` |
| 10 | Subagents | A fresh context is the feature | `sheru_coding/subagents.py` |
| 11 | MCP | One tool can stand in for a hundred | `sheru_coding/mcp.py` |
| 12 | Assembly and evals | Put it together, then measure whether each part helps | `sheru_coding/agent.py`, `evals/` |

After chapter 5 you have a usable agent. Chapters 6 to 9 make it last through long work. Chapters 10 to 12 extend and measure it.

## Rules

- **Size:** `agent.py` is at most 150 lines in chapter 1 and 600 in chapter 12, not counting blank lines and comments. If a chapter needs more, it is teaching two ideas.
- **One new idea.** The difference from the previous chapter should be readable in one sitting. If an earlier feature is not needed for the lesson, leave it out and say so.
- **Dependencies:** `openai` and `pydantic`, plus `rich` from chapter 3, `anthropic` from chapter 4, `tiktoken` from chapter 6 and `mcp` in chapter 11.
- **Same settings everywhere:** `SHERU_BASE_URL`, `SHERU_MODEL` and `SHERU_API_KEY`, defaulting to a local server.
- **Honest numbers.** Token costs in READMEs come from a script in the repo, not from estimates.
- **Safety note.** Chapters 1 to 4 run commands without asking. Each says so at the top, and by default works in a temporary folder.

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
