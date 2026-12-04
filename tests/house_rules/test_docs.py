"""Every fact a markdown file states about the repo must still be true.

Commands, paths, links, package names and imports in the docs are checked
against the code, so a doc cannot drift from what it describes.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from functools import cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

DOCS = sorted(
    ROOT / name
    for name in subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "*.md"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
)

CODE_BLOCK = re.compile(r"```(\w*)\n(.*?)```", re.DOTALL)
PNPM_RUN = re.compile(r"\bpnpm run ([\w:.-]+)")
LINK = re.compile(r"\]\(([^)\s]+)\)")
REPO_PATH = re.compile(r"`((?:src|scripts|tests|\.github|\.claude)/[\w./@\[\]-]*)`")
PACKAGE_NAME = re.compile(r"@ocelescope/[\w-]+")
NAMED_IMPORT = re.compile(
    r"import\s*(?:type\s*)?\{([^}]*)\}\s*from\s*\"(@ocelescope/[\w-]+)\""
)
PIP_INSTALL = re.compile(r"pip install \"?([\w-]+)")


def _id(path: Path) -> str:
    return str(path.relative_to(ROOT))


def _code(doc: Path, *languages: str) -> list[str]:
    return [
        body
        for language, body in CODE_BLOCK.findall(doc.read_text())
        if not languages or language in languages
    ]


@cache
def _workspace_packages() -> dict[str, Path]:
    packages = {}
    for manifest in ROOT.glob("src/frontend/**/package.json"):
        if "node_modules" not in manifest.parts:
            packages[json.loads(manifest.read_text())["name"]] = manifest.parent
    return packages


@cache
def _catalog() -> set[str]:
    text = (ROOT / "pnpm-workspace.yaml").read_text()
    return set(re.findall(r'^\s+"?(@ocelescope/[\w-]+)"?:', text, re.MULTILINE))


@cache
def _python_packages() -> set[str]:
    names = set()
    for manifest in ROOT.glob("src/**/pyproject.toml"):
        names.add(tomllib.loads(manifest.read_text())["project"]["name"])
    return names


def _scripts(doc: Path) -> set[str]:
    for directory in doc.parents:
        manifest = directory / "package.json"
        if manifest.exists():
            return set(json.loads(manifest.read_text()).get("scripts", {}))
        if directory == ROOT:
            break
    return set()


_EXPORT_FROM = re.compile(r"export\s*(?:type\s*)?\{([^}]*)\}")
_EXPORT_DECL = re.compile(
    r"export\s+(?:declare\s+)?(?:const|let|function|class|type|interface|enum)\s+(\w+)"
)
_EXPORT_STAR = re.compile(r"export\s*\*\s*from\s*\"(\.[^\"]+)\"")


def _module(base: Path) -> Path | None:
    for candidate in (
        base,
        base.with_suffix(".ts"),
        base.with_suffix(".tsx"),
        base / "index.ts",
        base / "index.tsx",
    ):
        if candidate.is_file():
            return candidate
    return None


def _exports(entry: Path, seen: set[Path] | None = None) -> set[str] | None:
    """The names ``entry`` exports, or None when a re-exported module is not
    on disk (a generated client before ``pnpm run api:sync``) and the list
    is therefore unknown."""
    seen = seen if seen is not None else set()
    if entry in seen:
        return set()
    seen.add(entry)
    text = entry.read_text()
    names = set(_EXPORT_DECL.findall(text))
    for group in _EXPORT_FROM.findall(text):
        for item in group.split(","):
            item = item.strip().removeprefix("type ").strip()
            if item:
                names.add(item.split(" as ")[-1].strip())
    for target in _EXPORT_STAR.findall(text):
        module = _module(entry.parent / target)
        if module is None:
            return None
        nested = _exports(module, seen)
        if nested is None:
            return None
        names |= nested
    return names


@pytest.mark.parametrize("doc", DOCS, ids=_id)
def test_pnpm_scripts_exist(doc: Path) -> None:
    missing = set(PNPM_RUN.findall(doc.read_text())) - _scripts(doc)
    assert not missing, f"no such script in package.json: {sorted(missing)}"


@pytest.mark.parametrize("doc", DOCS, ids=_id)
def test_relative_links_resolve(doc: Path) -> None:
    broken = [
        target
        for target in LINK.findall(doc.read_text())
        if not re.match(r"[a-z]+:|#", target)
        and not (doc.parent / target.split("#")[0]).exists()
    ]
    assert not broken, f"broken links: {broken}"


@pytest.mark.parametrize("doc", DOCS, ids=_id)
def test_repo_paths_exist(doc: Path) -> None:
    missing = [
        path
        for path in REPO_PATH.findall(doc.read_text())
        if not (ROOT / path).exists()
    ]
    assert not missing, f"no such path: {missing}"


@pytest.mark.parametrize("doc", DOCS, ids=_id)
def test_package_names_exist(doc: Path) -> None:
    known = set(_workspace_packages()) | _catalog()
    unknown = set(PACKAGE_NAME.findall(doc.read_text())) - known
    unknown_pip = {
        name
        for name in PIP_INSTALL.findall(doc.read_text())
        if name not in _python_packages()
    }
    assert not unknown, f"no such npm package: {sorted(unknown)}"
    assert not unknown_pip, f"no such python package: {sorted(unknown_pip)}"


@pytest.mark.parametrize("doc", DOCS, ids=_id)
def test_named_imports_exist(doc: Path) -> None:
    missing = []
    for block in _code(doc, "ts", "tsx"):
        for names, package in NAMED_IMPORT.findall(block):
            directory = _workspace_packages().get(package)
            if directory is None:
                continue
            exported = _exports(directory / "src" / "index.ts")
            if exported is None:
                continue
            for name in names.split(","):
                name = name.strip().removeprefix("type ").split(" as ")[0].strip()
                if name and name not in exported:
                    missing.append(f"{name} from {package}")
    assert not missing, f"not exported: {missing}"


def test_ocelescope_readme_examples_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ocelescope import OCEL

    source = tmp_path / "source.duckdb"
    shutil.copy(ROOT / "data/event_logs/order-management.db", source)
    with OCEL.read_duckdb(source) as log:
        log.write(tmp_path / "order-management.sqlite")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(
        "PATH", f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"
    )
    readme = ROOT / "src/ocelescope/README.md"
    for block in _code(readme, "python"):
        subprocess.run([sys.executable, "-c", block], check=True)
    for block in _code(readme, "bash"):
        for line in block.splitlines():
            if line.startswith("ocelescope "):
                subprocess.run(line.split(), check=True, capture_output=True)
