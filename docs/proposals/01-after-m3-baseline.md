# Proposal 01: changes after the M3 baseline

**Status:** A, B and C approved and built on 2026-12-25. B did not decide C: see the [roadmap](../specs/09-roadmap.md#status). D, the tier 2b spending limit, was approved separately and run on 2026-12-25 and 26: see its outcome below.

## The goal, stated plainly

Sheru has two jobs, in this order:

1. **Educational.** Someone with basic Python can read it and learn how a coding agent works. Each chapter adds one idea, and the packages stay small enough to read.
2. **Useful.** With the same model, tasks and limits, Sheru solves about as many tasks as Pi: the 95% interval for the difference stays above -5 points ([spec 08](../specs/08-evals.md#what-we-claim)). It does this while using at most 1.10 times Pi's tokens.

That is the whole claim. Sheru does not aim to:

- **Beat Pi,** or pass every task Pi passes. Pi is a larger, mature project, and on small samples the same harness passes a task one day and fails it the next.
- **Chase a leaderboard.** A leaderboard score mostly measures the model.
- **Copy Pi.** Sheru reads Pi and learn-claude-code ([references](../references.md)) so that it does not reinvent what they already worked out. It writes its own code, and keeps only the parts that can be taught.

So every change below has to pass three tests:

- **It is general:** no fixes aimed at one benchmark task (fairness rule 5).
- **It is teachable:** it fits a chapter, or the chapter rules say why not.
- **It pays for itself:** the tokens it adds are measured.

## What M3 found

| Run | Sheru | Pi 1.12.0 | Tokens per solved attempt |
|---|---|---|---|
| Tier 1, Qwen locally, 10 tasks × 3 | 30 / 30 | 30 / 30 | Sheru 0.58 × Pi |
| Tier 2a, Haiku 5.5, 8 tasks × 1 | 6 / 8 | 6 / 8 | Sheru 0.71 × Pi |

Reports: [tier 1](../../evals/reports/2026-12-25-tier1-qwen2/summary.md) and [tier 2a](../../evals/reports/2026-12-25-2a-haiku/summary.md).

- **One gap has a clear cause: image input.** On chess-best-move the board is a PNG. Sheru's `read` rejects binary files, so the model rebuilt the board from pixel values and got it wrong. Pi passed the image to the model and solved it in 36 seconds.
- **Two other gaps are not shown yet, because nothing tested them:**
  - *Context beyond the window.* Spec 08 asks tier 1 for "a task that needs more context than the window holds". long-log does not meet this, because `grep` finds the answer without reading the whole log. Sheru has no compaction until M4, so a full context ends its run, while Pi summarizes and keeps going. Haiku's 1M window hides this; a 32K local window would not.
  - *Images in tier 1.* None of the 10 tasks uses one.
- **No change proposed for build-cython-ext.** Sheru passed 10 of 11 hidden tests. It ran the project's tests from its source folder, while the checker ran them on the installed package. That is a judgment call by the model, and a prompt rule about it would be aimed at one task.

## Proposal A: image input in `read`

**What Pi does** (`ai/src/types.ts`, `coding-agent/src/core/tools/read.ts`, `ai/src/api/*.ts`):

- **Message type:** an `ImageContent` block (base64 data and MIME type) can appear in user messages and tool results.
- **The `read` tool:** it detects images by their bytes, resizes them, and adds a text line naming the file, so the model can tell images apart.
- **Models without image input:** it still sends the image, and marks the result for the user.
- **OpenAI-style chat APIs:** a tool message there can hold only text. So Pi sends a placeholder in the tool message, followed by a user message with the image.
- **Anthropic:** images can go inside a tool result, except in error results.

learn-claude-code has no image support, so there is nothing to compare there.

**What Sheru would do:** the same design, smaller.

1. **[Spec 02](../specs/02-ai.md), types:** add `ImageBlock(mime_type, data)`. `ToolResultMessage` gets `images: list[ImageBlock] = []` next to its `text`, so existing code and chapters keep working. `ModelProfile` gets `image_input: bool`. Images in user messages wait until the CLI needs them, for example pasting a screenshot.
2. **[Spec 02](../specs/02-ai.md), adapters:**
   - *Anthropic:* image blocks go inside `tool_result`. For error results they follow as a separate user block, as Pi does.
   - *OpenAI-compatible:* a placeholder in the tool message, then a user message with `image_url` data URLs.

   Profiles without image input never send images.
3. **[Spec 04](../specs/04-coding.md), `read`:** recognize PNG, JPEG, GIF and WebP from their first bytes, the four formats Claude accepts.
   - *Limit:* refuse files over 5 MB, with a message suggesting a command to shrink them. Claude's limit is 10 MB in base64, and Claude scales large images down on its side ([vision docs](https://platform.claude.com/docs/en/build-with-claude/vision)), so Sheru needs no resizing library. Pi resizes because it supports more providers with stricter limits.
   - *Models without image input:* `read` returns a plain message saying this model cannot see images, instead of an error the model would try to work around.
   - *Other binary files* are still rejected.
4. **Cost:**
   - *Per image:* Claude counts about one token per 28×28-pixel patch, so a 640×640 board costs about 530 tokens.
   - *Fixed prompt:* the `read` description grows by about 10 tokens, measured against the 1,500-token budget.
5. **[Spec 01](../specs/01-architecture.md):** move "image input" out of "Not in v1".
6. **Teaching:** add a section and an exercise to chapter 4, "Providers and local models". Images show its main idea well: one message format, and each vendor adapter maps it differently. OpenAI-style APIs cannot put images in tool messages; Anthropic can. Chapters 1 to 3 stay text only.

**Checked already:** your local `qwen-local` server accepts `image_url` input and described a test pixel correctly. So the local model can use this too.

## Proposal B: tier 1 tasks that test the missing pieces

Add three tasks to `evals/local/`, each with a hidden test, as before:

| Task | Tests | Why it is general |
|---|---|---|
| `screenshot-error` | Read a PNG of an error message, then fix the code that causes it | Reading images is a common need: screenshots, charts, diagrams |
| `long-session` | A change that needs reading about 60K tokens of code in several files, more than a 32K window holds. Searching with `grep` alone is not enough | Spec 08 already requires this task. Large repositories do this to every agent |
| `many-results` | Fix about 20 small failures, each needing a test run whose output stays in the history | Long tasks fill the context with old tool results; this is learn-claude-code's s08 argument |

**What they decide:** if Sheru fails `long-session` and `many-results` where Pi passes, compaction moves ahead of the rest of M4 (see C). If Sheru passes them, it stays where it is.

These run on your local server in minutes, instead of the 2 to 5 hours that Terminal-Bench would take there.

## Proposal C: roadmap order

```text
now:  A (image input)  →  B (new tier 1 tasks)  →  tier 1 run
then: tier 2b on Haiku  →  M4
```

- **2b runs before compaction.** On Haiku's 1M window, compaction rarely matters. 2b then still measures what [roadmap](../specs/09-roadmap.md) says M3 measures: the prompt, tools and loop, before optional features.
- **Image input counts as a core tool change, not an optional feature,** so it belongs before 2b.
- **If B shows the context gap,** M4 starts with chapters 6 and 7 (context budget, compaction) before sessions and skills. *Since renumbered 10 and 11, when bridge chapters 6 to 9 were added, then 11 and 12, when chapter 10 on measuring was added.* The spec already describes that design, drawn from both references:
  - *From learn-claude-code s08:* shrink tool results first, summarize second.
  - *From Pi's `compaction.ts`:* never split a call from its result, use a summary with fixed headings, and update it later.

  Nothing new to design; only the order changes.

## Proposal D: tier 2b

- **Tasks:**
  - *Sample:* 30 tasks from the 89 in `terminal-bench@2.0`, chosen with a recorded seed before any run.
  - *Exclusions:* the 10 tasks of the 2a sample, which have now been studied and so count as tuning tasks (rule 5), and any task whose setup fails for both harnesses, listed in the report.
- **Runs:** 3 attempts each, for both harnesses: 180 attempts.
- **Cost estimate:**
  - *Basis:* 2a averaged $0.005 per attempt.
  - *Expected total:* 2b's tasks are larger, so allowing three times that gives about $3.
  - *Proposed limit:* $10, enforced by `run_paid.py`.
- **Time:** about 6 to 10 hours at this machine's speed, under x86 emulation. It can run overnight; it uses no local model.

**Outcome, 2026-12-26.** D was approved with a $10 limit and run: [report](../../evals/reports/2026-12-26-2b-haiku/summary.md).

- **The estimate was low.** As the harnesses reported it, 2b cost $5.00, not $3. The runner's cautious estimate doubles reported cost, so it reached the $10 limit with 9 of round 3's 30 tasks left. The limit was raised to $15 with approval, and those 9 were run. It ended at $10.11.
- **So was the time:** about 18 hours of running, not 6 to 10. Long tasks such as `make-doom-for-mips` and `install-windows-3.11` used their whole time limit in most attempts.
- **One task was excluded for both:** `torch-pipeline-parallelism`, whose test ran out of time under emulation twice for both harnesses.
- **Next time,** estimate from 2b's own cost per attempt, about $0.028 as reported, and expect a day.

## Small corrections found on the way

- **Spec 08** names Qwen3.5-9B as the first local candidate. The runs used `qwen-local` (Qwen4-35B-A3B), so it should say that.
- **Reports** show "Cost: unknown" for local models. "Local, no price" would be clearer.
- **Harbor's QEMU tasks** failed for both harnesses because Debian's mirror returned 404 during setup. They should be checked again before 2b, and listed if they still fail.

## Decisions needed

1. Approve A, image input in `read` and the spec 01, 02 and 04 changes?
2. Approve B, three new tier 1 tasks?
3. Approve C's order: 2b before compaction, unless B shows the gap?
4. Tier 2b's $10 limit is a separate approval, asked for once A and B are done.
