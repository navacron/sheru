# Proposal 05: stop failing runs sooner, and five chat tools

**Status:** built on 2026-12-29, on branch `feat/stop-and-chat-tools`. The tier 1b check of the limit is still to run.

## Part 1: a lower turn limit

### Why

On tier 1b, Sheru solves as many tasks as Pi but uses about 7.8 times its tokens per solved attempt ([proposal 03](03-tier-1b.md#step-2-fixes-from-step-1)). Most of the extra goes on failures: 7 runs to the 200-turn limit cost about 4 M tokens each.

### What the recorded runs say

A turn limit changes nothing before it is reached. So its effect can be computed exactly from the runs already recorded, with no new run: cut each run at the limit, and count a task solved after the limit as failed.

**Longest solved run on each night:**

| Night | Longest solved runs, in turns |
|---|---|
| Tier 1b baseline, Qwen | 40, 84, 85 |
| Tier 1b after #14, Qwen | 43, 59, 60 |
| Tier 1, 3 rounds, Qwen | 18, 18, 100 |
| Tier 1 after #14, Qwen | 7, 11, 20 |
| 2b, 3 rounds, Claude Haiku 5.5 | 31, 43, 55 |

The run at 100 turns, `helper-bugs`, ended with its answer on turn 100.

**Each limit applied to the two tier 1b nights:**

| Limit | Tokens saved | Tokens per solved attempt | Solved tasks lost |
|---|---|---|---|
| 200 (now) | none | 2.38 M and 2.78 M | none |
| 150 | 14% and 19% | 2.03 M and 2.24 M | none |
| 120 | 28% and 34% | 1.71 M and 1.84 M | none |
| 100 | 38% and 44% | 1.47 M and 1.56 M | none, but `helper-bugs` would have had no turn to spare |

The limit becomes **120**: the largest saving that still leaves room above every solved run.

A rule that stops a run making no progress was also checked. Most failures kept editing files to the end. Only 3 of the 23 failures on the second 1b night went more than 100 turns without a change, so such a rule would add little to the limit.

### What it does not fix

Even at 100 turns, Sheru would use about 4 times Pi's tokens per solved attempt. Pi does not have a cheaper way to fail: it ends 17 of its 25 failures on a reply cut off at the output limit, after few turns, and Sheru now recovers from that. Going much lower would cost tasks Sheru solves, which need up to 100 turns.

**For the maintainer to decide:** whether the 1.10 target should be measured differently. Two candidates:
- **Tokens on tasks both harnesses solve.** There Sheru uses 2.4 times Pi's, and the same or less on 9 of 11.
- **Uncached tokens.** Cached tokens cost little on a local server.

This proposal reports the numbers and changes no target.

### Change

- `max_turns` falls from 200 to 120 in the agent, `CodingAgent` and `--max-turns`.
- In a chat, reaching the limit is not the end: you can type "continue".
- Evals then use 120. The next tier 1b report should match this table's estimate, which also checks the method.

## Part 2: five chat tools

These are the next gaps against Pi 1.12.0 after [proposal 04](04-everyday-chat.md).

| Command | Does |
|---|---|
| `/copy` | Copy the last answer to the clipboard: `pbcopy` on macOS, `wl-copy` or `xclip` on Linux, `clip.exe` in WSL. Otherwise it uses the terminal's OSC 52 sequence, which also works over SSH |
| `/export [PATH]` | Write the session as Markdown, or as HTML if `PATH` ends in `.html`: your messages, the answers, and each tool call with its result, cut to a few lines. The default is `sheru-ID.md` in this folder |
| `/later TEXT` | A message sent when the current task finishes, not at its next turn. Typed while Sheru works, it waits for the prompt like any command. This is Pi's follow-up message |
| `/fork N` | A new session holding the conversation from before your message N, and that message is shown again to edit. The old session is not changed |
| `/clone` | A new session holding a copy of this one, to try something without losing the original |

**Prompt templates.** Each Markdown file in `~/.config/sheru/prompts/` becomes a command: `review.md` is `/review`.
- **Project templates** live in `.sheru/prompts/` and load only in a trusted folder, like the project's skills.
- **Frontmatter:** `description:` is shown in `/help`.
- **Substitutions:**

| In the template | Becomes |
|---|---|
| `$1` to `$9` | One argument |
| `$@` or `$ARGUMENTS` | All the arguments |
| `${1:-default}` or `${@:-default}` | The argument, or a default if it is missing |

- **Arguments** are split as a shell would, so `/review "error handling"` is one argument.
- **Names:** a built-in command keeps its name, and a template with the same name is skipped with a warning.

### Measured, 2026-12-29

One night of the 37 tier 1b tasks at 120 turns, Sheru only, compared with the night before at 200 ([report](../../evals/reports/2026-12-29-tier1b-t120/summary.md)). Pi was not run again: its version and settings did not change.

| | 200 turns | 120 turns |
|---|---|---|
| Solved | 14 | 12 |
| All tokens | 38.9M | 28.9M |
| Tokens per solved attempt | 2.78M | 2.41M |
| Uncached input tokens | 2.85M | 2.34M |
| Runs ending at the limit | 7 | 9 |
| Mean turns | 63 | 51 |

- **Tokens fell 26%,** close to the estimate of 28–34%.
- **The limit did not cost a task.** Four tasks solved the night before failed, and two failed then were solved. Each of the four took at most 60 turns when it was solved, and the only one that reached 120 (git-leak-recovery) had been solved in 7. compile-compcert ran out of time, which a turn limit does not change. The swing of six tasks in one night is the noise one attempt per task gives.
- **Per solved attempt** fell less than the estimate, 13% and not 34%, because two fewer tasks were solved. Against Pi it is 6.8 times, from 7.8.
- **The limit stays at 120.**

**A bug the run found.** On dna-assembly a script stuck in a loop printed one warning for 40 minutes. The bash tool sent every chunk as live output and kept all of it in memory, so Sheru's event log reached 2.6 GB. Now the tool keeps only the end in memory, shows 100,000 characters live, and saves at most 50 MB of the full output. The model saw the same result before and after. The archived log keeps the first 2,000 of its 1.3 million live-output events.

## Checks

- **The limit:** after the next tier 1b run, compare its tokens and solved tasks with the table above. Done: see Measured.
- **Offline tests:**
  - `/copy`: with each clipboard tool and with the fallback.
  - `/export`: both formats.
  - `/later`: while working and at the prompt.
  - `/fork` and `/clone`: what each new session holds, with the old one unchanged.
  - Templates: substitution, quoting, frontmatter, trust, and a clash with a built-in command.
- **By hand on `qwen-local`.**

**Checked by hand on `qwen-local`, 2026-12-29:**
- **A template:** `/explain` from a test prompts folder was listed in `/help`, its `$@` was filled in, and Qwen answered it.
- **`/later`** was sent as a normal message.
- **`/fork 2`** started a session holding message 1, showed message 2 to send again, and left the original as it was.
- **`/export out.html`** wrote the page.
- **Not tried by hand:** `/copy`, which would have overwritten the real clipboard, and `/clone`. The offline tests cover both.

