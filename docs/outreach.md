# Outreach: blog posts and video

Sheru is meant to teach, so explaining it outside the repo is part of the work. The plan is a short series of posts on [navacron.com](https://navacron.com), an animated video on YouTube, and links in both directions: posts link the repo and the video, the video links the posts and the repo, and the repo's README links both.

## Rules

- **Numbers come from the repo.** Every figure in a post or video comes from a report's `results.json`, the [ledger](../evals/ledger.md), an [ablation study](../evals/ablations/README.md) or `scripts/chapter_tokens.py`, and links to it. If a number changes, the post says so.
- **Say what the evidence cannot show.** A comparison over 8 tasks cannot separate two harnesses, and a post says that next to the number. No parity claim before tier 2c ([spec 08](specs/08-evals.md#what-we-claim)).
- **Credit the sources.** Posts name [learn-claude-code](https://github.com/shareAI-lab/learn-claude-code) and [Pi](https://github.com/earendil-works/pi), as the README does.
- **The chapters are the source.** A post explains one chapter's idea for people who will not open the repo, and ends with a link to the chapter for those who will. Code in a post is copied from a chapter's `agent.py`, so its tests cover it.
- **Drafts live in `docs/posts/`** until published, so they are reviewed like code. The author publishes them; nothing here posts automatically.

## Posts

| # | Working title | Built from | Ready when |
|---|---|---|---|
| 1 | An agent is a loop: building a coding agent in 65 lines | Chapters 1 and 2 | Now |
| 2 | What local model servers actually send: streaming, tool calls and their quirks | Chapters 7 and 9, with `doctor` results | Now |
| 3 | Measuring a coding agent honestly: Sheru against Pi on Terminal-Bench | Chapter 10, then the tier 1, 2a and 2b reports and the ledger | After the 2b report |
| 4 | Does it earn its tokens? Ablations of context, skills and subagents | The ablation studies | M5 |
| 5 | What it took to match Pi, or not | Tier 2c | M6 |

Posts 1 and 2 aim at people who run local models and want to understand or build an agent. Post 3 is about method: what a benchmark is, how to compare two harnesses fairly, and what one comparison can and cannot show. Chapter 10's two runs of the same agent, 83% and then 67%, make the point about noise before any comparison with Pi.

## Video

One animated explainer of about 5 minutes, made with [Remotion](https://www.remotion.dev/) from the chapter diagrams. Remotion builds video from React code, so the animation is versioned with the repo and can be re-rendered when the numbers change.

Storyboard, one scene per idea:

1. **The loop** (chapter 1): the prompt goes to the model, a tool call comes back, the result goes in, around again.
2. **Tools and errors** (chapter 2): a bad argument becomes an error the model reads and fixes.
3. **A stream in pieces** (chapter 7): chunks arrive and `Reply` assembles a tool call. A server numbering every call 0 glues two together, then the fix splits them.
4. **Async and Ctrl+C** (chapter 8): three reads run together; a long command is cancelled, and every call still gets a result.
5. **Know your model** (chapter 9): the context check fills the window and the start goes missing on a misconfigured server.
6. **Measuring** (chapter 10): a fresh folder, the agent, then the hidden test; the same agent scores 83% and then 67%.
7. **Measured against Pi** (post 3): the ledger's numbers, with their intervals shown, not hidden.

The source would live in `docs/video/`, with the rendered file uploaded to YouTube by the author. It is worth making after the 2b report, so scene 6 has real numbers.

## Links to add when published

- README: a "Read and watch" line under the badges, with the series and the video.
- Each chapter README: "Also explained in" with its post, where one exists.
- Each post and the video description: the repo, the matching chapter and the other posts.
