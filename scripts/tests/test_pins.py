"""Pin check (ADR A0006, plan §3.2 and §7 step 1): one fixture project per
rule, each failing on that rule only, and the passing fixtures, including the
owner's root-project table."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import check_pins, guardrails

POLICY = guardrails.load_policy()
FIXTURES = Path(__file__).parent / "fixtures" / "pins"


def stub_lock_check(project: Path) -> bool:
    """`uv lock --check` stand-in: only the lock_stale fixture is stale."""
    return project.name != "lock_stale"


def rules(name: str) -> set[str]:
    return {f.rule for f in check_pins.check_project(FIXTURES / name, POLICY, stub_lock_check)}


class PinCheckTest(unittest.TestCase):
    EXPECTED = {
        # Owner's table (second review, B3) and the valid project.
        "valid": set(),
        "root_virtual": set(),
        "root_editable": set(),
        "non_registry_local_path": {"non_registry_source"},
        "non_registry_editable": {"non_registry_source"},
        "non_registry_git": {"non_registry_source"},
        "non_registry_index": {"non_registry_source"},
        # One fixture per remaining rule.
        "no_lock": {"no_lock"},
        "lock_stale": {"lock_stale"},
        "unpinned_project": {"unpinned"},
        "unpinned_optional": {"unpinned"},
        "unpinned_groups": {"unpinned"},
        "unpinned_build": {"unpinned"},
        "not_allowed": {"not_allowed"},
    }

    def test_every_fixture(self) -> None:
        for name, expected in self.EXPECTED.items():
            with self.subTest(fixture=name):
                self.assertEqual(rules(name), expected)

    def test_every_fixture_is_listed(self) -> None:
        on_disk = {p.name for p in FIXTURES.iterdir() if p.is_dir()}
        self.assertEqual(on_disk, set(self.EXPECTED))

    def test_no_pyproject_is_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(check_pins.check_project(Path(empty), POLICY, stub_lock_check), [])

    def test_root_project_exception_needs_the_project_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            shutil.copy(FIXTURES / "root_virtual" / "pyproject.toml", project)
            lock = (FIXTURES / "root_virtual" / "uv.lock").read_text(encoding="utf-8")
            (project / "uv.lock").write_text(lock.replace('name = "demo"', 'name = "other"'), encoding="utf-8")
            found = {f.rule for f in check_pins.check_project(project, POLICY, stub_lock_check)}
            self.assertEqual(found, {"non_registry_source"})


@unittest.skipUnless(shutil.which("uv"), "uv not installed (CI installs it with hashes)")
class RealUvLockCheckTest(unittest.TestCase):
    def test_fresh_lock_passes_and_stale_lock_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "pyproject.toml").write_text(
                '[project]\nname = "demo"\nversion = "0.1.0"\nrequires-python = ">=3.11"\ndependencies = []\n',
                encoding="utf-8",
            )
            subprocess.run(["uv", "lock", "--offline", "-q"], cwd=project, check=True)
            self.assertTrue(check_pins.uv_lock_check(project))
            (project / "pyproject.toml").write_text(
                '[project]\nname = "demo"\nversion = "0.2.0"\nrequires-python = ">=3.11"\ndependencies = []\n',
                encoding="utf-8",
            )
            self.assertFalse(check_pins.uv_lock_check(project))


if __name__ == "__main__":
    unittest.main()
