# Documentation

In the order most readers need them.

## Learn

| Read | For |
|---|---|
| [Chapters](../chapters/README.md) | Build an agent one idea at a time, starting from what a model and a token are |
| [Tour of the packages](codebase.md) | After chapter 9: where each idea lives in Sheru, and how to add a tool, a hook or a model setting |
| [Blog posts](posts) | Articles written from the chapters: [an agent is a loop](posts/01-an-agent-is-a-loop.md), and [what local servers send](posts/02-what-local-servers-send.md) |

## How Sheru is designed

One spec per layer, from the bottom up. Start with the architecture.

| Read | For |
|---|---|
| [Architecture](specs/01-architecture.md) | The four layers, how data flows through them, and the requirements |
| [sheru-ai](specs/02-ai.md) | Messages, providers, local models, images |
| [sheru-agent](specs/03-agent.md) | The loop, events and hooks |
| [sheru-coding](specs/04-coding.md) | Tools, permissions, context, sessions, skills, memory |
| [Subagents and MCP](specs/05-subagents-and-mcp.md) | Delegating work, and tools from other programs, at low token cost |
| [sheru-cli](specs/06-cli.md) | Commands, configuration, output modes |
| [Setup and advisor](specs/10-setup-and-advisor.md) | The first run, keys and sign-in; a cheap and a capable model together |

## How Sheru is measured

| Read | For |
|---|---|
| [Evals spec](specs/08-evals.md) | Benchmarks, fairness rules and spending limits |
| [Running the evals](../evals/README.md) | The commands, for Sheru, Pi and the paid tiers |
| [Ledger](../evals/ledger.md) | Every comparison with Pi in one table |
| [Ablations](../evals/ablations/README.md) | One study per feature: what it costs, and whether it helps |

## How the project is run

| Read | For |
|---|---|
| [Roadmap](specs/09-roadmap.md) | Build order, status and what each milestone must show |
| [Chapters spec](specs/07-chapters.md) | How chapters are written, and the plan for the rest |
| [Proposals](proposals) | Changes argued before they were built: [01](proposals/01-after-m3-baseline.md) after the first baseline, [02](proposals/02-installable-sheru.md) a one-command install, [03](proposals/03-tier-1b.md) harder local tasks, [04](proposals/04-everyday-chat.md) an everyday chat, [05](proposals/05-stop-sooner-and-chat-tools.md) a lower turn limit and five chat tools, [06](proposals/06-send-thinking-back.md) sending the model's thinking back, [07](proposals/07-openai-responses.md) OpenAI's Responses API |
| [Outreach](outreach.md) | The planned posts and video, and their rules |

## Background

| Read | For |
|---|---|
| [Research](research.md) | The evidence behind the design choices |
| [References](references.md) | The repositories studied, and where to look in each |
