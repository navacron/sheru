"""The `bash` tool."""

import asyncio
import atexit
import os
import signal
import tempfile
from functools import partial

from pydantic import BaseModel, Field
from sheru_agent import FunctionTool, ToolContext, ToolOutput

from .output import cap

DEFAULT_TIMEOUT = 120
DRAIN_SECONDS = 0.2  # after the shell exits, how long to wait for output still in the pipe

# Process groups left running in the background, stopped when Sheru exits.
_background: set[int] = set()


@atexit.register
def stop_background() -> None:
    for group in list(_background):
        try:
            os.killpg(group, signal.SIGKILL)
        except ProcessLookupError:
            pass
        _background.discard(group)


class BashArgs(BaseModel):
    command: str
    timeout: int = Field(DEFAULT_TIMEOUT, ge=1, le=3600, description="Seconds")


def _kill_group(process: asyncio.subprocess.Process) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


async def bash(args: BashArgs, ctx: ToolContext, *, keep_background: bool = False) -> ToolOutput:
    """Run the command in its own process group.

    By default the group is killed when the command ends, so nothing it started outlives it.
    With `keep_background`, as in Pi, the group is killed only on a timeout or a cancel, and
    otherwise when Sheru exits, so `slow-job &` keeps running and can be checked later.
    """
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

    async def read_output() -> None:
        assert process.stdout is not None
        while chunk := await process.stdout.read(4096):
            text = chunk.decode(errors="replace")
            chunks.append(text)
            await ctx.on_update(text)

    async def collect() -> None:
        reader = asyncio.create_task(read_output())
        if not keep_background:
            await reader  # until every process holding the pipe has ended
            await process.wait()
            return
        # A background job may keep the pipe open, so wait for the shell, not for the pipe.
        # Not with process.wait(): before Python 3.13 it also waits for the pipe to close.
        # returncode is set as soon as the shell exits.
        try:
            while process.returncode is None:  # noqa: ASYNC110 (no event to wait on)
                await asyncio.sleep(0.05)
            await asyncio.wait({reader}, timeout=DRAIN_SECONDS)
        finally:
            reader.cancel()

    timed_out = False
    finished = False
    try:
        await asyncio.wait_for(collect(), args.timeout)
        finished = True
    except TimeoutError:
        timed_out = True
    finally:
        if keep_background and finished:
            _background.add(process.pid)  # its group id: the shell led it
        else:
            _kill_group(process)  # on timeout, cancel, and by default always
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


def shell_tool(*, keep_background: bool = False) -> FunctionTool:
    return FunctionTool(
        "bash",
        "Run a shell command in the project folder. Search with rg.",
        BashArgs,
        partial(bash, keep_background=keep_background),
    )
