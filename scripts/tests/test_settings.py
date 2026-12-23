"""Claude Code deny rules and the setup record (A2 plan §7 T12-T13, §13 C2 T22).

Claude Code matches rules itself; these static tests check that the committed rules,
read with glob semantics (``*`` matches any text), deny and allow what the plan says.
The live check in Claude Code is T16, recorded in the evidence.
"""

from __future__ import annotations

import fnmatch
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
DENY = SETTINGS["permissions"]["deny"]


def rules(tool: str) -> list[str]:
    prefix = f"{tool}("
    return [r[len(prefix):-1] for r in DENY if r.startswith(prefix) and r.endswith(")")]


def read_denied(path: str) -> bool:
    return any(fnmatch.fnmatchcase(f"./{path}", pattern) for pattern in rules("Read"))


def bash_denied(command: str) -> bool:
    return any(fnmatch.fnmatchcase(command, pattern) for pattern in rules("Bash"))


class EnvReadRulesTest(unittest.TestCase):
    """T12."""

    def test_rules_present(self) -> None:
        self.assertIn("Read(./.env)", DENY)
        self.assertIn("Read(./.env.*)", DENY)

    def test_env_files_denied(self) -> None:
        for path in (".env", ".env.local", ".env.production", ".env.test.local", ".env.example"):
            with self.subTest(path=path):
                self.assertTrue(read_denied(path))

    def test_example_file_allowed(self) -> None:
        self.assertFalse(read_denied("env.example"))
        self.assertTrue((ROOT / "env.example").is_file())
        self.assertFalse((ROOT / ".env.example").exists())


class PushRulesTest(unittest.TestCase):
    """T13."""

    def test_pushes_to_main_denied(self) -> None:
        for command in ("git push origin main", "git push -f origin main", "git push origin HEAD:main",
                        "git push origin x:main", "git push --force-with-lease origin main"):
            with self.subTest(command=command):
                self.assertTrue(bash_denied(command))

    def test_branch_push_followed_by_main_allowed(self) -> None:
        for command in ("git push -u origin chore/x && gh pr create --base main",
                        "git push -u origin chore/cvn-n017-ea-s02-github-governance"):
            with self.subTest(command=command):
                self.assertFalse(bash_denied(command))

    def test_merge_and_ruleset_calls_denied(self) -> None:
        for command in ("gh pr merge 7 --squash", "gh pr merge 7 --admin", "gh api repos/x/y/rulesets",
                        "gh api repos/x/y/branches/main/protection", "gh ruleset list"):
            with self.subTest(command=command):
                self.assertTrue(bash_denied(command))


class SetupRecordTest(unittest.TestCase):
    """T22: the target configuration provides the pre-change capture."""

    def test_capture_table(self) -> None:
        text = (ROOT / "documentation/process/GITHUB_SETUP.md").read_text(encoding="utf-8")
        self.assertIn("| Setting | Before | Target | Observed |", text)
        for row in ("Rulesets on this repository", "Merge methods", "Actions workflow permissions", "Dependabot",
                    "Secret scanning, push protection", "CodeRabbit"):
            with self.subTest(row=row):
                self.assertRegex(text, re.compile(r"^\| " + re.escape(row), re.MULTILINE))
        self.assertIn("**disable** the A2 ruleset", text)
        self.assertIn("Capture before any change", text)


if __name__ == "__main__":
    unittest.main()
