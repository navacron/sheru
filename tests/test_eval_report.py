"""The statistics in evals/report.py."""

import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "report", Path(__file__).parent.parent / "evals/report.py"
)
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


def run(label: str, outcomes: dict[str, list[float]], tokens: int = 100) -> "report.Run":
    attempts = [
        report.Attempt(task, reward, tokens, 0, 10, None, 1.0, 3, None)
        for task, rewards in outcomes.items()
        for reward in rewards
    ]
    return report.Run(label, label, "v", "m", attempts)


def test_identical_runs_have_a_zero_interval():
    same = {f"t{n}": [1, 0, 1] for n in range(10)}
    mean, low, high, n = report.paired_difference(run("a", same), run("b", same))
    assert (mean, low, high, n) == (0, 0, 0, 10)
    assert report.verdict(low, high).startswith("meets")


def test_difference_is_paired_by_task():
    candidate = run("a", {"easy": [1, 1], "hard": [0, 0]})
    baseline = run("b", {"easy": [1, 1], "hard": [1, 0], "only-here": [1]})
    mean, low, high, n = report.paired_difference(candidate, baseline)
    assert n == 2 and mean == -0.25
    assert low <= mean <= high


def test_a_wide_interval_is_inconclusive():
    candidate = run("a", {f"t{n}": [n % 2] for n in range(6)})
    baseline = run("b", {f"t{n}": [1 - n % 2] for n in range(6)})
    _, low, high, _ = report.paired_difference(candidate, baseline)
    assert report.verdict(low, high).startswith("inconclusive")


def test_tokens_per_solved_counts_failed_attempts_too():
    assert report.tokens_per_solved(run("a", {"t": [1, 0, 0, 1]}, tokens=90)) == 200
    assert report.tokens_per_solved(run("a", {"t": [0]})) is None


def test_copied_configurations_lose_environment_values(tmp_path):
    config = {
        "agent": {"env": {"ANTHROPIC_API_KEY": "sk-a****xyz"}},
        "trials": [{"env": {"A": "1"}}],
    }
    (tmp_path / "config.json").write_text(__import__("json").dumps(config))
    report.redact(tmp_path)
    text = (tmp_path / "config.json").read_text()
    assert "sk-a" not in text and '"A": "<redacted>"' in text


def test_results_hold_what_the_summary_says():
    candidate = run("sheru", {"a": [1, 1], "b": [0, 1]})
    baseline = run("pi", {"a": [1, 0], "b": [0, 0]})
    data = report.results("tier1", "2026-12-25", candidate, baseline, {}, "feature on")
    assert data["difference"]["mean"] == 0.5 and data["difference"]["tasks"] == 2
    assert data["candidate"]["per_task"] == {"a": [1, 1], "b": [0, 1]}
    assert data["candidate"]["success"] == 0.75 and data["change"] == "feature on"
    assert data["fixed_tokens"] is None  # "v" is not a commit


def test_the_ledger_lists_each_report(tmp_path):
    ledger_spec = importlib.util.spec_from_file_location(
        "ledger", Path(__file__).parent.parent / "evals/ledger.py"
    )
    ledger = importlib.util.module_from_spec(ledger_spec)
    ledger_spec.loader.exec_module(ledger)
    folder = tmp_path / "2026-12-25-tier1"
    folder.mkdir()
    candidate = run("sheru", {"a": [1, 1], "b": [0, 1]})
    baseline = run("pi", {"a": [1, 0], "b": [0, 0]})
    data = report.results("tier1", "2026-12-25", candidate, baseline, {}, "feature on")
    (folder / "results.json").write_text(json.dumps(data))
    text = ledger.ledger(tmp_path)
    assert "[tier1](reports/2026-12-25-tier1/summary.md) | feature on" in text
    assert "| 75.0% | 25.0% | +50.0 (" in text


def test_a_timed_out_attempt_counts_the_tokens_it_used(tmp_path):
    """Harbor writes no agent_result when it stops an attempt at its time limit, but Sheru's
    log has each finished request's usage (Codex review of PR 7)."""
    trial = tmp_path / "round-1" / "chess__abc"
    (trial / "agent").mkdir(parents=True)
    (trial / "result.json").write_text(
        json.dumps(
            {
                "task_name": "chess",
                "agent_info": {"name": "sheru", "version": "v"},
                "agent_result": {"n_input_tokens": None, "metadata": None},  # as Harbor writes
                "verifier_result": None,
                "exception_info": {"exception_type": "AgentTimeoutError"},
            }
        )
    )
    usage = {"input_tokens": 10, "cache_read_tokens": 100, "cache_write_tokens": 5}
    lines = [{"type": "turn_end", "usage": usage | {"output_tokens": 7}}] * 2
    lines.insert(1, {"type": "model_delta", "text": "x"})
    (trial / "agent" / "sheru.jsonl").write_text(
        "\n".join(json.dumps(line) for line in lines) + "\nnot json\n"
    )
    attempt = report.load(tmp_path).attempts[0]
    assert (attempt.input_tokens, attempt.cached_tokens, attempt.output_tokens) == (230, 200, 14)
    assert attempt.turns == 2 and attempt.reward == 0.0
