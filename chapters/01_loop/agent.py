"""Chapter 1: a model, one tool and a loop make an agent.

WARNING: this runs shell commands written by a model, without asking you. It starts in an empty
temporary folder, but nothing stops a command from reaching the rest of your computer.

    uv run chapters/01_loop/agent.py
"""

import json
import os
import subprocess
import tempfile

from openai import OpenAI

SYSTEM = "You are a coding agent. Use bash to do what the user asks. Reply briefly when done."

# How the tool is described to the model.
BASH = {
    "type": "function",
    "function": {
        "name": "bash",
        "description": "Run a shell command and return its output.",
        "parameters": {
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"],
        },
    },
}


def bash(command: str, cwd: str) -> str:
    """What the tool actually does."""
    print(f"$ {command}")
    try:
        done = subprocess.run(
            command, shell=True, cwd=cwd, capture_output=True, text=True, timeout=120
        )
    except subprocess.TimeoutExpired:
        return "Error: the command took longer than 120 seconds"
    output = done.stdout + done.stderr
    return f"{output[-10_000:]}\n(exit code {done.returncode})"


def agent_loop(client: OpenAI, model: str, messages: list, cwd: str) -> str:
    """Ask the model, run what it asks for, and repeat until it stops asking."""
    while True:
        response = client.chat.completions.create(model=model, messages=messages, tools=[BASH])
        reply = response.choices[0].message
        messages.append(reply.model_dump(exclude_none=True))

        if not reply.tool_calls:
            return reply.content or ""

        for call in reply.tool_calls:
            try:
                output = bash(json.loads(call.function.arguments)["command"], cwd)
            except (ValueError, KeyError, TypeError) as error:
                output = f"Error: invalid arguments: {error}"
            messages.append({"role": "tool", "tool_call_id": call.id, "content": output})


def main() -> None:
    client = OpenAI(
        base_url=os.environ.get("SHERU_BASE_URL", "http://localhost:11434/v1"),
        api_key=os.environ.get("SHERU_API_KEY", "not-needed"),
    )
    model = os.environ.get("SHERU_MODEL") or client.models.list().data[0].id
    cwd = tempfile.mkdtemp(prefix="sheru-")
    print(f"{model} working in {cwd}. Ctrl+D to quit.")

    messages: list = [{"role": "system", "content": SYSTEM}]
    while True:
        try:
            messages.append({"role": "user", "content": input("\nyou> ")})
        except (EOFError, KeyboardInterrupt):
            return
        print(agent_loop(client, model, messages, cwd))


if __name__ == "__main__":
    main()
