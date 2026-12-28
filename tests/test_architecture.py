"""The rules in docs/specs/01-architecture.md, checked against the source."""

import ast
from pathlib import Path

ROOT = Path(__file__).parent.parent
LAYERS = ["sheru_ai", "sheru_agent", "sheru_coding", "sheru_cli"]  # lowest first
ONLY_IN = {
    "anthropic": "sheru_ai",
    "openai": "sheru_ai",
    "mcp": "sheru_coding",
    "mcp_types": "sheru_coding",
    "typer": "sheru_cli",
    "rich": "sheru_cli",
}


def imports(path: Path) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            names |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def test_packages_import_only_from_lower_layers():
    files = list(ROOT.glob("packages/*/src/*/**/*.py"))
    assert files
    for path in files:
        package = path.relative_to(ROOT).parts[3]
        above = set(LAYERS[LAYERS.index(package) + 1 :])
        used = imports(path)
        assert not used & above, f"{path} imports from a higher layer: {used & above}"
        for library, owner in ONLY_IN.items():
            assert library not in used or package == owner, f"{path} may not import {library}"


def test_loop_stays_small():
    loop = ROOT / "packages/sheru-agent/src/sheru_agent/loop.py"
    assert len(loop.read_text().splitlines()) < 300
