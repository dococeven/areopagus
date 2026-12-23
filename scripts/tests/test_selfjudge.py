"""Guardrails judge themselves (A2 plan §3.3.2, §7 T06-T09, §13 C4 T18).

T06 injects two policies into the real G5 rule with the same changed paths. T07-T09
run the gate on temporary git histories whose base holds the real evaluator and
policy. T18 reuses an evidence block after the base moved.
"""

from __future__ import annotations

import contextlib
import copy
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import guardrails, guardrails_gate
from scripts.guardrails import PullRequest
from scripts.tests import test_rules as rules

POLICY = guardrails.load_policy()
ROOT = Path(__file__).resolve().parents[2]
STORY = "CVN-N017-EA-S02"
GIT_ENV = {
    "GIT_AUTHOR_NAME": "test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
    # No background maintenance in throw-away repositories: `git commit` may start
    # `git maintenance run --auto`, whose lock file races the test's cleanup.
    "GIT_CONFIG_COUNT": "2",
    "GIT_CONFIG_KEY_0": "maintenance.auto",
    "GIT_CONFIG_VALUE_0": "false",
    "GIT_CONFIG_KEY_1": "gc.auto",
    "GIT_CONFIG_VALUE_1": "0",
}


def weakened(policy: dict, *removed: str) -> dict:
    copy_ = copy.deepcopy(policy)
    prefixes = copy_["paths"]["sensitive"]["prefixes"]
    copy_["paths"]["sensitive"]["prefixes"] = [p for p in prefixes if p not in removed]
    return copy_


def weakened_text(*removed: str) -> str:
    text = guardrails.POLICY_PATH.read_text(encoding="utf-8")
    for prefix in removed:
        line = f'  "{prefix}",\n'
        assert text.count(line) >= 1, prefix
        start = text.index("[paths.sensitive]")
        cut = text.index(line, start)
        text = text[:cut] + text[cut + len(line):]
    return text


class NoEvidenceRepo:
    def show(self, rev: str, path: str) -> None:
        return None

    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
        return False

    def changed_files(self, old: str, new: str) -> list[str]:
        return []

    def merges(self, old: str, new: str) -> list[str]:
        return []

    def changes(self, base: str, head: str) -> list:
        return []


class PolicyInjectionTest(unittest.TestCase):
    """T06: same changed paths, two policies, different G5 answers; the gate refuses."""

    def test_t06(self) -> None:
        pr = PullRequest(f"chore({STORY}): x", f"Story: {STORY}\nRefs #4\n", (), "b" * 40, "d" * 40)
        paths = ["scripts/guardrails.py"]
        applicable = guardrails.rule_g5(POLICY, pr, NoEvidenceRepo(), paths)
        candidate = guardrails.rule_g5(weakened(POLICY, "scripts/"), pr, NoEvidenceRepo(), paths)
        self.assertFalse(applicable.ok, applicable.detail)
        self.assertTrue(candidate.ok, candidate.detail)
        outcome = lambda r: "PASS" if r.ok else "FAIL"  # noqa: E731
        self.assertFalse(guardrails_gate.combine([("applicable", outcome(applicable)), ("candidate", outcome(candidate))]))


@unittest.skipUnless(shutil.which("git"), "git not installed")
class GitHistory(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = Path(tempfile.mkdtemp())
        self.git("init", "-q", "-b", "main")

    def tearDown(self) -> None:
        shutil.rmtree(self.dir)

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.dir, env={**os.environ, **GIT_ENV}, capture_output=True, text=True, check=True
        ).stdout.strip()

    def write(self, rel: str, text: str) -> None:
        path = self.dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")


class SelfJudgeGitTest(GitHistory):
    """T07-T09: the base holds the real evaluator and policy."""

    def setUp(self) -> None:
        super().setUp()
        self.write("README.md", "x\n")
        self.write("scripts/guardrails.py", (ROOT / "scripts/guardrails.py").read_text(encoding="utf-8"))
        self.write(guardrails.POLICY_REPO_PATH, guardrails.POLICY_PATH.read_text(encoding="utf-8"))
        self.base = self.commit("base")
        self.git("checkout", "-q", "-b", "feature")

    def gate(self, head: str, title: str):
        env = {"PR_TITLE": title, "PR_BODY": f"Story: {STORY}\nRefs #4\n", "PR_LABELS": "[]",
               "BASE_SHA": self.base, "HEAD_SHA": head, "PATH": os.environ.get("PATH", "")}
        with contextlib.redirect_stdout(io.StringIO()) as out:
            passed, evaluations = guardrails_gate.gate(self.dir, env, 60)
        return passed, {ev.side: ev for ev in evaluations}, out.getvalue()

    def g5(self, evaluation: guardrails_gate.Evaluation) -> str:
        return {rule: result for rule, result, _ in evaluation.results()}["G5"]

    def weaken(self, *removed: str) -> str:
        self.write(guardrails.POLICY_REPO_PATH, weakened_text(*removed))
        evaluator = self.dir / "scripts/guardrails.py"
        evaluator.write_text(evaluator.read_text(encoding="utf-8") + "\n# weakened\n", encoding="utf-8")
        return self.commit("weaken")

    def test_t07_policy_file_is_itself_protected(self) -> None:
        passed, ev, out = self.gate(self.weaken("scripts/"), f"chore({STORY}): weaken")
        self.assertFalse(passed)
        self.assertEqual((ev["applicable"].outcome, self.g5(ev["applicable"])), ("FAIL", "fail"), out)
        self.assertEqual((ev["candidate"].outcome, self.g5(ev["candidate"])), ("FAIL", "fail"), out)

    def test_t08_weakened_candidate_still_judged_by_applicable(self) -> None:
        passed, ev, out = self.gate(self.weaken("scripts/", ".github/"), f"chore({STORY}): weaken")
        self.assertEqual(ev["candidate"].outcome, "PASS", out)
        self.assertEqual((ev["applicable"].outcome, self.g5(ev["applicable"])), ("FAIL", "fail"), out)
        self.assertFalse(passed)

    def test_t09_legitimate_change_passes(self) -> None:
        self.write("documentation/notes.md", "A note.\n")
        passed, ev, out = self.gate(self.commit("notes"), f"docs({STORY}): notes")
        self.assertTrue(passed, out)
        self.assertEqual((ev["applicable"].outcome, ev["candidate"].outcome), ("PASS", "PASS"))


class StaleEvidenceTest(GitHistory):
    """T18: an evidence block reused after the base moved and the branch was updated."""

    def setUp(self) -> None:
        super().setUp()
        self.write("README.md", "x\n")
        self.base = self.commit("base")
        self.git("checkout", "-q", "-b", "feature")
        self.write("scripts/tool.py", "VALUE = 1\n")
        self.write(rules.PLAN, rules.dossier("Plan text"))
        self.write(rules.PR_DOSSIER, rules.dossier("PR review text", "## Verdict\n\n**Verdict**:\n"))
        self.reviewed = self.commit("change")
        self.write(rules.PR_DOSSIER, rules.dossier("PR review text", rules.VERDICT_PASSED))
        self.head = self.commit("verdict")
        self.block = rules.evidence(
            reviewed_base_sha=f'"{self.base}"',
            reviewed_head_sha=f'"{self.reviewed}"',
            dossier_sha256=f'"{rules.digest(rules.dossier("PR review text"))}"',
        )

    def g5(self, base: str, head: str) -> guardrails.Result:
        pr = PullRequest(f"feat({rules.STORY}): x", rules.body(self.block), (), base, head)
        results = guardrails.evaluate(POLICY, pr, guardrails.GitRepo(self.dir))
        return {r.rule: r for r in results}["G5"]

    def move_main(self) -> str:
        self.git("checkout", "-q", "main")
        self.write("scripts/other.py", "OTHER = 1\n")
        new_base = self.commit("main moves")
        self.git("checkout", "-q", "feature")
        return new_base

    def test_t18_control_valid_before_the_base_moves(self) -> None:
        result = self.g5(self.base, self.head)
        self.assertTrue(result.ok, result.detail)

    def test_t18_rebased_branch_invalidates_the_evidence(self) -> None:
        new_base = self.move_main()
        self.git("rebase", "-q", "main")
        result = self.g5(new_base, self.git("rev-parse", "HEAD"))
        self.assertFalse(result.ok)
        self.assertIn("not an ancestor", result.detail)

    def test_t18_merged_base_invalidates_the_evidence(self) -> None:
        new_base = self.move_main()
        self.git("merge", "-q", "--no-edit", "main")
        result = self.g5(new_base, self.git("rev-parse", "HEAD"))
        self.assertFalse(result.ok)
        self.assertIn("merge commit", result.detail)


if __name__ == "__main__":
    unittest.main()
