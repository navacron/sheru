# Proposal 06: send the model's thinking back

**Status:** built and measured on two nights, 2026-12-30 and 31. Reports: [tier1b-think](../../evals/reports/2026-12-30-tier1b-think/summary.md), [tier1b-night](../../evals/reports/2026-12-31-tier1b-night/summary.md).

## The question

On the 37 hard tasks of [tier 1b](03-tier-1b.md), Sheru and Pi run the same model, Qwen on the same local server, with the same limits. Yet Sheru used 6.8 times Pi's tokens per solved attempt. Even on tasks both solved, it took 2.5 to 5 times the turns.

## Step by step

1. **Where the tokens go.** On most tasks both solved, Sheru used the same or fewer tokens than Pi. Three were outliers: git-multibranch (56 turns against Pi's 18), sqlite-with-gcov (40 against 16) and count-dataset-tokens (43 against 9). No large tool output was involved. Each extra turn sends the whole conversation again, so the cost was the number of turns.
2. **How the turns differ.** Turn by turn on git-multibranch, Sheru ran one small command per turn and almost never thought before it. Pi thought on most turns and wrote larger commands that did several steps at once.
3. **Across every run.** After the first turn, Sheru's replies had thinking on 9% of turns, both nights. Pi's had it on 72%, about four times as much text. Tool calls per turn were the same, 1.05.
4. **The cause, in the code.** Sheru's OpenAI-compatible provider dropped thinking when it sent the conversation back. A comment said why: "servers disagree on where it would go". Pi sends it back in the field it arrived in, here `reasoning_content` (`convertMessages` in Pi's `openai-completions.ts`).
5. **Does the server use it?** Yes. The same conversation is 189 prompt tokens without the thinking and 429 with it. Qwen's chat template shows the model its reasoning since the last user message, and in an agent run that is every turn.
6. **Why it matters.** The model saw a history in which it never thought, and copied it: it stopped planning after the first turn, and moved in small steps that needed more turns.

## Change

- `ThinkingBlock` gains `field`: the field an OpenAI-compatible server streamed it in.
- The provider sends each block back in that field. Blocks from other providers have no field and are not sent, as before.
- Only the model that wrote a block gets it back (`ThinkingBlock.model`). After `/model` switches to another model, its earlier thinking is left out, as Pi does: the new model would read it as part of the visible reply.
- After the history is edited, as by compaction, thinking is still removed, as before.
- Chapters 7 to 17 send it back in `reasoning_content`, and chapter 7 explains why.

## Measured

First the 10 tasks where Sheru had been most expensive, then all 37, one attempt each. Pi's results are its run of 2026-12-29, at the same version and settings.

| All 37 tasks | Sheru before (120 turns) | Sheru now | Pi |
|---|---|---|---|
| Solved | 12 | **18** | 13 |
| Turns with thinking, after the first | 9% | 36% | 72% |
| Mean turns | 51 | 37 | n/a |
| All tokens | 28.4M | 20.7M | 4.6M |
| Tokens per solved attempt | 2.37M | **1.15M** | 0.36M |
| On the 13 tasks both solved | | **1.23 × Pi** | |

- **Success: +13.5 points against Pi, 95% interval +2.7 to +24.3.** It is the first tier 1b run whose whole interval is above the −5 target. Sheru solved every task Pi solved, and five more: video-processing, build-cython-ext, chess-best-move, regex-log and headless-terminal.
- **Tokens per solved attempt halved, to 3.2 times Pi's,** from 6.8. On tasks both solved Sheru uses 1.23 times Pi's tokens, and the same or fewer on 7 of 13.
- **The rest of the gap is failed runs:** 16.2M of Sheru's 20.7M. Six failures ran to the 120-turn limit at about 2M each. Pi ends most of its failures within four turns, on a reply cut off at the output limit.
- **Time:** Sheru took 584 s per task on average, Pi 251 s.
- Tokens of Sheru's runs that timed out are counted from its own log, as Harbor records none for them. Pi's two timeouts count none, so Pi's figures are a little low.

## The same night with Pi, 2026-12-31

Both harnesses from main, with no tuning ([report](../../evals/reports/2026-12-31-tier1b-night/summary.md)).

| | Sheru | Pi |
|---|---|---|
| Solved, this night | 16 | 18 |
| Solved, the night before | 18 | 13 |
| Solved over both nights | 34 of 74 | 31 of 74 |
| Tokens per solved attempt | 1.42M | 0.35M (4.05 ×) |
| Tasks both solved, tokens | 2.01M | 0.64M (3.14 ×) |

- **Success is level.** Pi gained five tasks between nights at the same version and settings, and Sheru lost two. With one attempt a task, a night moves by about five tasks either way, so neither night's lead means anything. The first night's +13.5 points does not hold.
- **The token gain holds.** Tokens per solved attempt were 6.8 × Pi's before the change and 3.2 and 4.1 × after it. Sheru still thought on only a third of its turns, against two thirds for Pi.
- **Tasks both solved depend on a few long runs.** Here one run, git-multibranch, used 1.4M tokens over 88 turns: `sshpass` would not install, so Qwen wrote and debugged its own password tool. Without it the 13 tasks cost 1.16 × Pi's, and the median task 1.1 ×.
- **Failed runs** still use most of Sheru's tokens, 17.6M of 22.7M.

## Caveats

- One attempt per task. Success needs several rounds, or more tasks, to separate the two harnesses.
- Only Qwen on one server was measured. Servers that read `reasoning` get it back in `reasoning`.

## Next

- Done: the 37 tasks again with Pi, the same night. Success is level and the token gain holds.
- The 1.10 token target is now within reach on tasks both solve. What is left is spending less on failed runs.
