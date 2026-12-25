"""Print the tokens Sheru sends with every request: system prompt plus core tool definitions.

Counted with the same tokenizer and rules as the budget test in sheru-coding. report.py runs this
against the commit an eval tested, so each result records the fixed cost of that version.

    uv run scripts/fixed_tokens.py
"""

import inspect
import json
from pathlib import Path

import tiktoken
from sheru_coding import core_tools, system_prompt


def count(images: bool) -> int:
    encoder = tiktoken.get_encoding("o200k_base")
    kwargs = {"images": images} if "images" in inspect.signature(core_tools).parameters else {}
    tools = json.dumps([spec.model_dump() for spec in core_tools(**kwargs).specs()])
    # /app is the folder eval tasks run in, so this is what each attempt sent. The prompt names
    # the folder, so the count changes slightly elsewhere.
    prompt = system_prompt(Path("/app"), instructions=[])
    return len(encoder.encode(prompt)) + len(encoder.encode(tools))


def main() -> None:
    has_images = "images" in inspect.signature(core_tools).parameters
    print(json.dumps({"text": count(False), "images": count(True) if has_images else None}))


if __name__ == "__main__":
    main()
