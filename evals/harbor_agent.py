"""Run Sheru inside Harbor, next to its built-in Pi agent.

    PYTHONPATH=. uv run --group evals harbor run -p evals/local \\
        -a evals.harbor_agent:SheruAgent -m local/qwen-local \\
        --ae SHERU_BASE_URL=http://host.docker.internal:8000/v1

Sheru finds its model server through SHERU_BASE_URL, passed with --ae, so Harbor's endpoint
options are not used.

With `--ae SHERU_INTERRUPT_AFTER=N`, Sheru is killed with SIGKILL once N tool calls have
finished, as a crash would, and then `sheru -c` continues the saved session. This measures
M4's second exit criterion: a killed session resumes. Tasks that finish in fewer calls are
never killed; `metadata.interrupted` says which were.

ANTHROPIC_API_KEY, SHERU_API_KEY, OPENROUTER_API_KEY and OPENAI_API_KEY are taken from the host
environment. For an advisor (ablation 004): --ae SHERU_ADVISOR_MODEL=provider/name and
--ae SHERU_ADVISOR_CONFIRM=0, since no one is there to confirm.
"""

import asyncio
import json
import shlex
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import override

from harbor.agents.installed.base import BaseInstalledAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

ROOT = Path(__file__).resolve().parent.parent
UV_VERSION = "0.14.0"
WHEELS = "/installed-agent/sheru-wheels"
PATH = 'export PATH="$HOME/.local/bin:$PATH"'
EVENTS = "sheru.jsonl"
INTERRUPTED = "interrupted"
CONTINUE = (
    "Sheru was stopped in the middle of this task and has been restarted. Continue the task "
    "from where you left off."
)
# Passed into the container when set on the host: OpenRouter and OpenAI for an advisor there.
KEY_NAMES = ("ANTHROPIC_API_KEY", "SHERU_API_KEY", "OPENROUTER_API_KEY", "OPENAI_API_KEY")


def commit() -> str:
    """The Sheru version under test: the commit, marked if the working tree has changes."""
    head = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True).stdout
    return f"{head}-dirty" if dirty else head


def build_wheels(folder: Path) -> list[Path]:
    command = ["uv", "build", "--all-packages", "--wheel", "--out-dir", str(folder), "-q"]
    subprocess.run(command, cwd=ROOT, check=True)
    return sorted(folder.glob("*.whl"))


class SheruAgent(BaseInstalledAgent):
    @staticmethod
    @override
    def name() -> str:
        return "sheru"

    @override
    def version(self) -> str | None:
        return commit()

    @override
    async def install(self, environment: BaseEnvironment) -> None:
        """Install uv and the Sheru wheels built from this checkout."""
        await self.ensure_system_dependencies(environment, ("curl",))
        with tempfile.TemporaryDirectory(prefix="sheru-wheels-") as folder:
            wheels = await asyncio.to_thread(build_wheels, Path(folder))
            await environment.upload_dir(folder, WHEELS)
        cli = next(w.name for w in wheels if w.name.startswith("sheru_cli-"))
        others = " ".join(f"--with {WHEELS}/{w.name}" for w in wheels if w.name != cli)
        await self.exec_as_agent(
            environment,
            command=(
                "set -euo pipefail; "
                f"curl -LsSf https://astral.sh/uv/{UV_VERSION}/install.sh | sh >/dev/null; "
                f"{PATH}; "
                f"uv tool install -q --python 3.12 {WHEELS}/{cli} {others}; "
                "sheru --version"
            ),
        )

    @override
    async def run(
        self, instruction: str, environment: BaseEnvironment, context: AgentContext
    ) -> None:
        """Run `sheru --json --yolo -p`. `--yolo` is acceptable: each task has its own container."""
        if not self.model_name:
            raise ValueError("Pass a model with -m, for example local/qwen-local")
        variable = f"SHERU_TASK_{uuid.uuid4().hex.upper()}"
        logs = self.environment_logs_dir
        events = shlex.quote(str(logs / EVENTS))
        stderr = shlex.quote(str(logs / "sheru.stderr"))
        marker = shlex.quote(str(logs / INTERRUPTED))
        sheru = f"sheru --json --yolo --model {shlex.quote(self.model_name)}"
        await self.exec_as_agent(
            environment,
            command=(
                f"{PATH}; "
                'N="${SHERU_INTERRUPT_AFTER:-0}"; '
                f'printf "%s" "${variable}" | {sheru} -p - > {events} 2> {stderr} & '
                "pid=$!; "
                # Watch the events; at the Nth finished tool call, kill as a crash would.
                'while [ "$N" -gt 0 ] && kill -0 $pid 2>/dev/null; do '
                f'if [ "$(grep -c \'"type":"tool_end"\' {events})" -ge "$N" ]; then '
                f"kill -9 $pid; touch {marker}; break; fi; sleep 0.2; done; "
                "wait $pid; code=$?; "
                f"if [ -f {marker} ]; then "
                f"printf '%s' {shlex.quote(CONTINUE)} | {sheru} -c -p - >> {events} 2>> {stderr}; "
                "code=$?; fi; "
                f"echo $code > {shlex.quote(str(logs / 'exit_code'))}; "
                # 1 is a provider or internal error: report it. Hitting a limit is a result.
                '[ "$code" != 1 ]'
            ),
            env={variable: self.render_instruction(instruction), **self.keys()},
        )

    def keys(self) -> dict[str, str]:
        """API keys from the host, read as Harbor's own agents do, so none is on a command line
        or in a saved job configuration."""
        found = {name: self._get_env(name) for name in KEY_NAMES}
        return {name: value for name, value in found.items() if value}

    @override
    def populate_context_post_run(self, context: AgentContext) -> None:
        path = self.logs_dir / EVENTS
        if not path.exists():
            return
        result = None
        for line in path.read_text().splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") == "result":
                result = event
        if result is None:
            return
        usage = result["usage"]
        interrupted = (self.logs_dir / INTERRUPTED).exists()
        if interrupted:
            # The killed run wrote no result line, so add up every turn of both runs.
            usage = turn_totals(path)
        # Harbor counts cached tokens as part of the input.
        context.n_input_tokens = (
            usage["input_tokens"] + usage["cache_read_tokens"] + usage["cache_write_tokens"]
        )
        context.n_cache_tokens = usage["cache_read_tokens"]
        context.n_output_tokens = usage["output_tokens"]
        context.cost_usd = usage["cost_usd"]
        context.metadata = {
            "reason": result["reason"],
            "turns": result["turns"],
            "interrupted": interrupted,
        }
        if result.get("subagents"):
            # The tokens above already include the children's (spec 05); this splits them out.
            context.metadata["subagents"] = result["subagents"]
        if result.get("todo"):  # ablation 006: whether the model used the list at all
            context.metadata["todo"] = result["todo"]
        advisor = result.get("advisor")
        if advisor:
            # Tokens above are the working model's. The cost is the whole spend, advisor
            # included, since that is what an advisor trades for success (ablation 004).
            context.metadata["advisor"] = advisor
            extra = advisor["usage"].get("cost_usd")
            if context.cost_usd is not None:
                context.cost_usd = None if extra is None else context.cost_usd + extra


def turn_totals(path: Path) -> dict:
    """Usage summed over every turn_end event: each holds one request's usage."""
    fields = ("input_tokens", "cache_read_tokens", "cache_write_tokens", "output_tokens")
    total: dict = dict.fromkeys(fields, 0) | {"cost_usd": 0.0}
    for line in path.read_text().splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") != "turn_end":
            continue
        for field in fields:
            total[field] += event["usage"][field]
        cost = event["usage"].get("cost_usd")
        total["cost_usd"] = (
            None if cost is None or total["cost_usd"] is None else total["cost_usd"] + cost
        )
    return total
