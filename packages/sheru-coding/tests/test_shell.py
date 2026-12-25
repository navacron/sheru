"""The bash tool."""

import asyncio
import os
from pathlib import Path

import pytest
from sheru_agent import ToolContext
from sheru_coding import shell_tool


async def run(cwd: Path, command: str, seconds: int = 120, updates: list | None = None):
    async def on_update(text: str) -> None:
        if updates is not None:
            updates.append(text)

    tool = shell_tool()
    args = {"command": command, "timeout": seconds}
    return await tool.run(args, ToolContext(cwd=cwd, call_id="c", on_update=on_update))


async def test_runs_in_the_project_folder_and_reports_exit_code(tmp_path):
    out = await run(tmp_path, "pwd; echo oops >&2; exit 3")
    assert str(tmp_path.resolve()) in out.text
    assert "oops" in out.text and "[exit code 3]" in out.text
    assert out.details["exit_code"] == 3


async def test_streams_output(tmp_path):
    updates: list[str] = []
    await run(tmp_path, "echo one; sleep 0.1; echo two", updates=updates)
    assert "".join(updates) == "one\ntwo\n"


async def test_long_output_keeps_the_end_and_saves_the_rest(tmp_path):
    out = await run(tmp_path, "seq 1 10000")
    assert "10000" in out.text and "\n1\n" not in out.text
    saved = out.text.split("Full output: ")[1].split("]")[0]
    with open(saved) as file:  # noqa: ASYNC230
        assert file.read().startswith("1\n2\n")
    os.unlink(saved)


async def test_timeout_stops_the_whole_process_group(tmp_path):
    marker = tmp_path / "survived"
    out = await run(tmp_path, f"(sleep 2; touch {marker}) & sleep 30", seconds=1)
    assert out.is_error and "Stopped after 1 seconds" in out.text
    await asyncio.sleep(2.5)
    assert not marker.exists()


async def test_cancel_stops_the_command(tmp_path):
    marker = tmp_path / "survived"
    task = asyncio.create_task(run(tmp_path, f"sleep 1; touch {marker}"))
    await asyncio.sleep(0.3)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    await asyncio.sleep(1.2)
    assert not marker.exists()
