"""Run the real loop against a real model, on a small task that can be checked.

    uv run scripts/live_check.py --server ollama
    uv run scripts/live_check.py --server http://my-machine:8080/v1 --model my-model
    uv run scripts/live_check.py --anthropic claude-haiku-5-5      # paid

Its tools can only read and write files directly inside a temporary folder.
"""

import argparse
import asyncio
import os
import sys
import tempfile
import time
from pathlib import Path

import openai
from pydantic import BaseModel
from sheru_agent import (
    AgentConfig,
    FunctionTool,
    ModelDelta,
    ToolEnd,
    ToolOutput,
    ToolRegistry,
    ToolStart,
    TurnEnd,
    run_agent,
)
from sheru_ai import (
    LOCAL_SERVERS,
    AnthropicProvider,
    ModelProfile,
    OpenAICompatProvider,
    TextDelta,
    Usage,
    local_profile,
    normalize_base_url,
)

PROMPT = (
    "numbers.txt has one number per line. Read it, then write only their sum to total.txt. "
    "Reply with one short sentence when the file is written."
)


class Read(BaseModel):
    name: str


class Write(BaseModel):
    name: str
    content: str


def inside(cwd: Path, name: str) -> Path:
    if Path(name).name != name or name in ("", ".", ".."):
        raise ValueError("Use a plain file name, without folders")
    return cwd / name


async def read(args: Read, ctx) -> ToolOutput:
    return ToolOutput(text=inside(ctx.cwd, args.name).read_text())


async def write(args: Write, ctx) -> ToolOutput:
    inside(ctx.cwd, args.name).write_text(args.content)
    return ToolOutput(text=f"Wrote {args.name}")


async def attempt(provider, model: ModelProfile) -> bool:
    usage = Usage()

    async def show(event) -> None:
        match event:
            case ModelDelta(delta=TextDelta(text=text)):
                print(text, end="", flush=True)
            case ToolStart(call=call):
                print(f"\n[{call.name}] {call.arguments}")
            case ToolEnd(output=output) if output.is_error:
                print(f"  error: {output.text}")
            case TurnEnd(usage=used):
                usage.input_tokens += used.input_tokens + used.cache_write_tokens
                usage.cache_read_tokens += used.cache_read_tokens
                usage.output_tokens += used.output_tokens

    with tempfile.TemporaryDirectory(prefix="sheru-") as folder:
        cwd = Path(folder)
        (cwd / "numbers.txt").write_text("17\n25\n100\n")
        config = AgentConfig(
            provider=provider,
            model=model,
            system="You are a coding agent. Use your tools to do what the user asks.",
            tools=ToolRegistry(
                [
                    FunctionTool("read", "Read a text file.", Read, read, sequential=False),
                    FunctionTool("write", "Create or replace a file.", Write, write),
                ]
            ),
            cwd=cwd,
            max_turns=8,
        )
        started = time.monotonic()
        end = await run_agent(config, [], PROMPT, show)
        total = cwd / "total.txt"
        passed = end.reason == "done" and total.exists() and total.read_text().strip() == "142"
    print(
        f"\n{'PASS' if passed else 'FAIL'}: ended with {end.reason!r}"
        f"{f' ({end.error})' if end.error else ''}, {time.monotonic() - started:.1f}s, "
        f"{usage.input_tokens} new + {usage.cache_read_tokens} cached tokens in, "
        f"{usage.output_tokens} out"
    )
    return passed


async def main() -> int:
    parser = argparse.ArgumentParser(description="Check the agent loop against a real model")
    parser.add_argument("--server", default="ollama", help="ollama, lmstudio, mlx or a URL")
    parser.add_argument("--model", help="default: the first model the server lists")
    parser.add_argument("--anthropic", metavar="MODEL", help="use Anthropic instead (paid)")
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()

    if args.anthropic:
        provider = AnthropicProvider()
        model = ModelProfile(id=args.anthropic, context_window=200_000, max_output_tokens=8_000)
    else:
        url = normalize_base_url(LOCAL_SERVERS.get(args.server, args.server))
        key = os.environ.get("SHERU_API_KEY")
        name = args.model
        if not name:
            try:
                client = openai.AsyncOpenAI(base_url=url, api_key=key or "not-needed")
                name = (await client.models.list()).data[0].id
            except (openai.OpenAIError, IndexError):
                print(f"No models found at {url}. Is the server running, with a model available?")
                return 1
        provider = OpenAICompatProvider(url, key)
        model = local_profile(name)

    passed = 0
    for run in range(1, args.runs + 1):
        print(f"\n--- {model.id}, run {run} of {args.runs}")
        passed += await attempt(provider, model)
    print(f"\n{passed} of {args.runs} runs passed")
    return 0 if passed == args.runs else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
