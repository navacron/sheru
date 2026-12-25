"""Print what each chapter's system prompt and tool definitions add to every request.

Counted with one fixed tokenizer, so chapters can be compared. Your model's own count will
differ somewhat. The first run downloads the tokenizer's vocabulary.

    uv run scripts/chapter_tokens.py
"""

import importlib.util
import json
import sys
from pathlib import Path

import tiktoken


def main() -> None:
    encoder = tiktoken.get_encoding("o200k_base")
    for path in sorted(Path(__file__).parent.parent.glob("chapters/*/agent.py")):
        spec = importlib.util.spec_from_file_location(path.parent.name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        tools = getattr(module, "TOOLS", None) or [module.BASH]
        prompt = len(encoder.encode(module.SYSTEM))
        definitions = len(encoder.encode(json.dumps(tools, default=vars)))
        total = prompt + definitions
        print(f"{path.parent.name}: system {prompt}, tools {definitions}, total {total}")


if __name__ == "__main__":
    main()
