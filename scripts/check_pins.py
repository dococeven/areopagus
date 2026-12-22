#!/usr/bin/env python3
"""Pin check of the `repo-hygiene` job (ADR A0006). Standard library only.

Runs only when `pyproject.toml` exists. Rules, each reported with its id:

- ``no_lock``: `pyproject.toml` without `uv.lock`;
- ``lock_stale``: `uv lock --check` fails;
- ``unpinned``: a requirement in `[project] dependencies`, `optional-dependencies`,
  `[dependency-groups]` or `[build-system] requires` is not pinned with `==`;
- ``non_registry_source``: a `[tool.uv.sources]` entry, a `[[tool.uv.index]]`,
  an `index-url` or `extra-index-url`, or a lock entry whose source is not the
  public registry, except the root project itself (its `[project] name` with
  source `editable = "."` or `virtual = "."`);
- ``not_allowed``: a direct dependency missing from the allowed lists of
  `policy.toml`.
"""

from __future__ import annotations

import argparse
import dataclasses
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
POLICY_PATH = ROOT / ".github" / "guardrails" / "policy.toml"

LockCheck = Callable[[Path], bool]

PINNED = re.compile(
    r"^(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)"
    r"(?:\[[A-Za-z0-9._,\s-]+\])?"
    r"\s*==\s*[A-Za-z0-9][A-Za-z0-9.+!_-]*"
    r"\s*(?:;.*)?$"
)
NAME = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


@dataclasses.dataclass(frozen=True)
class Finding:
    rule: str
    detail: str


def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def uv_lock_check(project: Path) -> bool:
    result = subprocess.run(["uv", "lock", "--check"], cwd=project, capture_output=True, text=True)
    return result.returncode == 0


def _requirements(pyproject: dict[str, Any]) -> list[tuple[str, str]]:
    """(table, requirement) pairs of every requirement table."""
    out: list[tuple[str, str]] = []
    project = pyproject.get("project", {})
    out += [("project.dependencies", r) for r in project.get("dependencies", [])]
    for extra, reqs in project.get("optional-dependencies", {}).items():
        out += [(f"project.optional-dependencies.{extra}", r) for r in reqs]
    for group, reqs in pyproject.get("dependency-groups", {}).items():
        out += [(f"dependency-groups.{group}", r) for r in reqs if isinstance(r, str)]
    out += [("build-system.requires", r) for r in pyproject.get("build-system", {}).get("requires", [])]
    return out


def _name(requirement: str) -> str:
    match = NAME.match(requirement)
    return normalize(match.group(1)) if match else requirement


def check_project(project: Path, policy: dict[str, Any], lock_check: LockCheck = uv_lock_check) -> list[Finding]:
    pyproject_path = project / "pyproject.toml"
    if not pyproject_path.exists():
        return []
    pyproject = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    lock_path = project / "uv.lock"
    findings: list[Finding] = []

    if not lock_path.exists():
        findings.append(Finding("no_lock", "pyproject.toml without uv.lock"))
    elif not lock_check(project):
        findings.append(Finding("lock_stale", "uv lock --check failed"))

    for table, requirement in _requirements(pyproject):
        if not PINNED.match(requirement.strip()):
            findings.append(Finding("unpinned", f"{table}: {requirement}"))

    uv = pyproject.get("tool", {}).get("uv", {})
    for name in uv.get("sources", {}):
        findings.append(Finding("non_registry_source", f"tool.uv.sources: {name}"))
    if uv.get("index"):
        findings.append(Finding("non_registry_source", "tool.uv.index"))
    for key in ("index-url", "extra-index-url", "find-links"):
        if key in uv:
            findings.append(Finding("non_registry_source", f"tool.uv.{key}"))

    registry = policy["dependencies"]["registry"]
    root_name = normalize(pyproject.get("project", {}).get("name", ""))
    if lock_path.exists():
        lock = tomllib.loads(lock_path.read_text(encoding="utf-8"))
        for package in lock.get("package", []):
            name = normalize(package.get("name", ""))
            source = package.get("source", {})
            if source == {"registry": registry}:
                continue
            if name == root_name and source in ({"editable": "."}, {"virtual": "."}):
                continue
            findings.append(Finding("non_registry_source", f"uv.lock: {name} {source}"))

    deps = policy["dependencies"]
    runtime_allowed = {normalize(n) for n in deps["allowed_runtime"]}
    dev_allowed = {normalize(n) for n in deps["allowed_development"]}
    project_table = pyproject.get("project", {})
    runtime = list(project_table.get("dependencies", []))
    for reqs in project_table.get("optional-dependencies", {}).values():
        runtime += reqs
    for requirement in runtime:
        if _name(requirement) not in runtime_allowed:
            findings.append(Finding("not_allowed", f"runtime: {_name(requirement)}"))
    for reqs in pyproject.get("dependency-groups", {}).values():
        for requirement in reqs:
            if isinstance(requirement, str) and _name(requirement) not in dev_allowed | runtime_allowed:
                findings.append(Finding("not_allowed", f"development: {_name(requirement)}"))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pin check (ADR A0006)")
    parser.add_argument("project", nargs="?", type=Path, default=ROOT)
    parser.add_argument("--policy", type=Path, default=POLICY_PATH)
    args = parser.parse_args(argv)
    if not (args.project / "pyproject.toml").exists():
        print("rule=pin_check result=skip detail=\"no pyproject.toml\"")
        return 0
    with args.policy.open("rb") as handle:
        policy = tomllib.load(handle)
    findings = check_project(args.project, policy)
    for finding in findings:
        print(f"rule={finding.rule} result=fail detail={finding.detail!r}")
        print(f"::error title={finding.rule}::{finding.detail}")
    if not findings:
        print("rule=pin_check result=pass")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
