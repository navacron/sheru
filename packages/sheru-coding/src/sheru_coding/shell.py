"""The `bash` tool."""

import asyncio
import os
import signal
import tempfile

from pydantic import BaseModel, Field
from sheru_agent import FunctionTool, ToolContext, ToolOutput

from .output import cap

DEFAULT_TIMEOUT = 120


class BashArgs(BaseModel):
    command: str
    timeout: int = Field(DEFAULT_TIMEOUT, ge=1, le=3600, description="Seconds")


def _kill_group(process: asyncio.subprocess.Process) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


async def bash(args: BashArgs, ctx: ToolContext) -> ToolOutput:
    process = await asyncio.create_subprocess_exec(
        "bash",
        "-c",
        args.command,
        cwd=ctx.cwd,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        start_new_session=True,  # its own process group, so a timeout stops its children too
    )
    assert process.stdout is not None
    chunks: list[str] = []

    async def collect() -> None:
        assert process.stdout is not None
        while chunk := await process.stdout.read(4096):
            text = chunk.decode(errors="replace")
            chunks.append(text)
            await ctx.on_update(text)
        await process.wait()

    timed_out = False
    try:
        await asyncio.wait_for(collect(), args.timeout)
    except TimeoutError:
        timed_out = True
    finally:
        _kill_group(process)  # also on cancel, and for background children left running
    output = "".join(chunks)
    text, cut = cap(output, "tail")
    if cut:
        with tempfile.NamedTemporaryFile(
            "w", prefix="sheru-bash-", suffix=".log", delete=False
        ) as file:
            file.write(output)
        text = f"[Showing the end. Full output: {file.name}]\n{text}"
    if timed_out:
        return ToolOutput(text=f"{text}\n[Stopped after {args.timeout} seconds]", is_error=True)
    code = process.returncode
    return ToolOutput(text=f"{text}\n[exit code {code}]".lstrip("\n"), details={"exit_code": code})


def shell_tool() -> FunctionTool:
    return FunctionTool(
        "bash",
        "Run a shell command in the project folder. Search with rg.",
        BashArgs,
        bash,
    )
