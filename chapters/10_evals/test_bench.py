"""Offline tests for the bench. The agents here are tiny Python commands, so no model is needed."""

import importlib.util
import sys
import time
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("bench", Path(__file__).with_name("bench.py"))
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)
TASK = bench.TASKS / "fix-average"


def python(code: str) -> list[str]:
    """An agent that runs `code`. The instruction arrives as its last argument."""
    return [sys.executable, "-c", code]


@pytest.mark.parametrize("task", bench.tasks(), ids=lambda task: task.name)
def test_every_task_passes_with_its_solution_and_fails_untouched(task, tmp_path):
    assert bench.attempt(task, ["oracle"], 1, 60, tmp_path).reward == 1
    assert bench.attempt(task, ["nop"], 1, 60, tmp_path).reward == 0


def test_the_agent_sees_the_files_and_the_instruction_but_not_the_test(tmp_path):
    agent = python("import os, sys; print(sorted(os.listdir()), sys.argv[-1])")
    bench.attempt(TASK, agent, 1, 60, tmp_path)
    log = (tmp_path / "fix-average-1.log").read_text()
    assert "['stats.py'] `average([2, 4])` in stats.py returns 6" in log


def test_an_agent_that_runs_too_long_is_stopped_and_fails(tmp_path):
    start = time.monotonic()
    result = bench.attempt(TASK, python("import time; time.sleep(30)"), 1, 0.5, tmp_path)
    assert result.timed_out and result.reward == 0
    assert time.monotonic() - start < 10


def test_tokens_come_from_the_agent_report(tmp_path):
    report = '{"input_tokens": 900, "output_tokens": 100, "cached_tokens": 0}'
    agent = python(
        "from pathlib import Path\n"
        f"Path('.usage.json').write_text({report!r})\n"
        "Path('stats.py').write_text('def average(n):\\n    return sum(n) / len(n)\\n')"
    )
    result = bench.attempt(TASK, agent, 1, 60, tmp_path)
    assert (result.reward, result.input_tokens, result.output_tokens) == (1, 900, 100)


def make_run(name: str, rewards: dict[str, list[int]], tokens: int | None = 100) -> bench.Run:
    attempts = [
        bench.Attempt(task=task, round=n, reward=r, seconds=1, input_tokens=tokens, output_tokens=0)
        for task, values in rewards.items()
        for n, r in enumerate(values, 1)
    ]
    return bench.Run(name=name, agent=["x"], attempts=attempts)


def test_one_success_costs_all_the_tokens_spent_to_get_it():
    assert bench.tokens_per_solved(make_run("a", {"t": [1, 0, 0, 1]})) == 200
    assert bench.tokens_per_solved(make_run("a", {"t": [0, 0]})) is None
    assert bench.tokens_per_solved(make_run("a", {"t": [1]}, tokens=None)) is None


def test_runs_are_compared_task_by_task():
    a = make_run("a", {"x": [1, 1], "y": [1, 0], "z": [0, 0]})
    b = make_run("b", {"x": [1, 1], "y": [0, 0], "z": [0, 0], "only-b": [1, 1]})
    mean, low, high = bench.compare(a, b)
    assert mean == pytest.approx(0.5 / 3)  # only-b is not in a, so it is left out
    assert low == 0 and high == 0.5
    assert bench.compare(a, b) == (mean, low, high)  # the same every time
