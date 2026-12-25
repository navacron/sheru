# Sheru

A small coding-agent harness in Python that you can read, learn from and change.

Sheru has two halves:

- **Chapters:** twelve short, runnable lessons. Each adds one idea to an agent, starting from a loop with a single tool.
- **Packages:** the full version, split into four layers, with local models, subagents, MCP, permissions and a terminal UI.

> **Status: specification.** No harness code exists yet. The specs below are for review.

## Goals

1. **Easy to understand.** The agent loop fits in one file under 300 lines.
2. **Easy to change.** Features attach to the loop and can be removed without editing it.
3. **Light on context.** At most 1,500 tokens of prompt and core tool definitions.
4. **Good with local models**, not only hosted ones.
5. **Competitive.** Measured against Pi with the same model on the same tasks.

## Layers

```text
sheru-cli      Typer + Rich: commands, rendering, approval prompts
    ↓
sheru-coding   tools · permissions · context · sessions · skills · memory · subagents · MCP
    ↓
sheru-agent    agent loop · events · hooks · tool registry
    ↓
sheru-ai       messages · streaming · Anthropic · OpenAI-compatible (OpenRouter, Ollama, LM Studio, MLX)
```

Each layer may import only from the layers below it.

## Specs

| Read | For |
|---|---|
| [Architecture](docs/specs/01-architecture.md) | Start here: layers, data flow, repo layout, requirements |
| [sheru-ai](docs/specs/02-ai.md) | Messages, providers, local models |
| [sheru-agent](docs/specs/03-agent.md) | The loop, events and hooks |
| [sheru-coding](docs/specs/04-coding.md) | Tools, permissions, context, sessions, skills, memory |
| [Subagents and MCP](docs/specs/05-subagents-and-mcp.md) | Delegation and external tools at low token cost |
| [sheru-cli](docs/specs/06-cli.md) | Commands, configuration, output modes |
| [Chapters](docs/specs/07-chapters.md) | The learning path |
| [Evals](docs/specs/08-evals.md) | Benchmarks, fairness rules, spending limits |
| [Roadmap](docs/specs/09-roadmap.md) | Build order and exit criteria |
| [Research](docs/research.md) | Evidence behind these choices, with sources |
| [References](docs/references.md) | The repositories studied, exact commits, and where to look |

## Credits

Sheru learns from [learn-claude-code](https://github.com/shareAI-lab/learn-claude-code) (teaching one mechanism at a time) and [Pi](https://github.com/earendil-works/pi) (layering and economy). Both are MIT licensed. Sheru's text and code are written from scratch.
