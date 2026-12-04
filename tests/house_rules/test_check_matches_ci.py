"""`pnpm run check` must cover every path CI checks, or a change that passes
locally fails in CI (3 of 9 agent runs added tests under tests/ that only
`./src/` was formatted for)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ("ruff check", "ruff format", "ty check")


def _targets(command: str, tool: str) -> set[str]:
    found: set[str] = set()
    for match in re.finditer(rf"uv run {tool}((?:[ \t]+[^\s&|;]+)*)", command):
        found |= {arg for arg in match.group(1).split() if not arg.startswith("-")}
    return found


@pytest.mark.parametrize("tool", TOOLS)
def test_check_covers_ci(tool: str) -> None:
    scripts = json.loads((ROOT / "package.json").read_text())["scripts"]
    local = set()
    for name in ("check:backend", "typecheck:backend"):
        local |= _targets(scripts[name], tool)
    ci = _targets((ROOT / ".github/workflows/ci.yml").read_text(), tool)
    assert ci, f"CI no longer runs {tool}"
    assert "." in local or ci <= local, (
        f"{tool}: CI checks {ci}, pnpm run check only {local}"
    )
