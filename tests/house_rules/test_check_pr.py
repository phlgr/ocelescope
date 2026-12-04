import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location(
    "check_pr", Path(__file__).resolve().parents[2] / "scripts/check_pr.py"
)
assert _spec is not None and _spec.loader is not None
check_pr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_pr)


@pytest.mark.parametrize(
    ("branch", "title"),
    [
        ("fix/plugin-runner-crash", ":bug: Fix plugin runner crash"),
        ("feat/add-filter-preset-dropdown", "✨ Add filter preset dropdown"),
        ("renovate/oxlint-1.x", ":arrow_up: Update dependency oxlint to v1.95.0"),
        ("chore/prune-agent-docs", ":fire: Prune agent docs"),
    ],
)
def test_accepts(branch: str, title: str) -> None:
    assert check_pr.problems(branch, title) == []


@pytest.mark.parametrize(
    ("branch", "title"),
    [
        ("my-branch", ":bug: Fix"),
        ("fix/Upper", ":bug: Fix"),
        ("fix/ok", "Fix plugin runner crash"),
        ("fix/ok", ":bug:"),
    ],
)
def test_rejects(branch: str, title: str) -> None:
    assert check_pr.problems(branch, title)
