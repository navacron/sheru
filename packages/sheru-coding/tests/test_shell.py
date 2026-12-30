"""The bash tool."""

import asyncio
import os
from pathlib import Path

import pytest
from sheru_agent import ToolContext
from sheru_coding import shell_tool
from sheru_coding.shell import stop_background


async def run(
    cwd: Path,
    command: str,
    seconds: int = 120,
    updates: list | None = None,
    keep_background: bool = False,
):
    async def on_update(text: str) -> None:
        if updates is not None:
            updates.append(text)

    tool = shell_tool(keep_background=keep_background)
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


async def test_a_flood_of_output_stays_bounded(tmp_path, monkeypatch):
    from sheru_coding import shell

    monkeypatch.setattr(shell, "SAVE_BYTES", 300_000)
    updates: list[str] = []
    out = await run(tmp_path, "seq 1 200000", updates=updates)  # about 1.3 MB
    assert "\n200000\n" in out.text
    live = "".join(updates)
    assert len(live) < shell.LIVE_CHARS + 5_000 and "Live output stops here" in live
    saved = out.text.split(" MB: ")[1].split("]")[0]
    with open(saved) as file:  # noqa: ASYNC230
        kept = file.read()
    assert kept.startswith("1\n2\n") and len(kept) == 300_000
    os.unlink(saved)


async def test_the_saved_output_limit_counts_bytes(tmp_path, monkeypatch):
    from sheru_coding import shell

    monkeypatch.setattr(shell, "SAVE_BYTES", 300_000)
    out = await run(tmp_path, "for i in $(seq 1 60000); do echo 'é€😀'; done")  # 600,000 bytes
    saved = out.text.split(" MB: ")[1].split("]")[0]
    assert os.path.getsize(saved) == 300_000  # noqa: ASYNC240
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


async def test_by_default_background_jobs_end_with_the_command(tmp_path):
    marker = tmp_path / "survived"
    out = await run(tmp_path, f"(sleep 0.5; touch {marker}) > /dev/null 2>&1 &")
    assert "[exit code 0]" in out.text
    await asyncio.sleep(1)
    assert not marker.exists()


async def test_kept_background_jobs_outlive_the_command(tmp_path):
    marker = tmp_path / "survived"
    out = await run(
        tmp_path, f"(sleep 0.5; touch {marker}) > /dev/null 2>&1 &", keep_background=True
    )
    assert "[exit code 0]" in out.text
    await asyncio.sleep(1)
    assert marker.exists()


async def test_a_kept_job_holding_the_output_does_not_hang_the_command(tmp_path):
    loop = asyncio.get_running_loop()
    start = loop.time()
    out = await run(tmp_path, "echo started; sleep 30 &", seconds=10, keep_background=True)
    assert "started" in out.text and "[exit code 0]" in out.text
    assert loop.time() - start < 5
    stop_background()


async def test_kept_jobs_are_stopped_when_sheru_exits(tmp_path):
    marker = tmp_path / "survived"
    await run(tmp_path, f"(sleep 0.5; touch {marker}) > /dev/null 2>&1 &", keep_background=True)
    stop_background()  # registered with atexit
    await asyncio.sleep(1)
    assert not marker.exists()


async def test_a_timeout_still_stops_kept_jobs(tmp_path):
    marker = tmp_path / "survived"
    cmd = f"(sleep 1.5; touch {marker}) > /dev/null 2>&1 & sleep 30"
    out = await run(tmp_path, cmd, seconds=1, keep_background=True)
    assert out.is_error
    await asyncio.sleep(1.5)
    assert not marker.exists()
