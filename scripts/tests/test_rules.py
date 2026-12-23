"""Guardrails G1-G6 (plan §3.3, §7 step 1): one failing and one passing case per
rule, the exemption labels, and every evidence-block and waiver defect."""

from __future__ import annotations

import dataclasses
import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import guardrails
from scripts.guardrails import Change, PullRequest

POLICY = guardrails.load_policy()
STORY = "CVN-N017-EA-S01"
BASE = "b" * 40
REVIEWED = "c" * 40
HEAD = "d" * 40
PLAN = "documentation/reviews/2026-12-15-plan.md"
PR_DOSSIER = "documentation/reviews/2026-12-23-pr-review.md"
POLICY_FILE = guardrails.POLICY_REPO_PATH
POLICY_TEXT = guardrails.POLICY_PATH.read_text(encoding="utf-8")

VERDICT_PASSED = (
    "## Verdict\n\n**Verdict**: `PASSED` · **Date**: 2026-12-23 · **Committee session**: `1234abcd` · "
    "**Meeting**: `meeting#7`\n\n**Blockers**: none\n\n**Owner decision**: accepted\n\n**Waiver**:\n"
)
VERDICT_REJECTED_WAIVED = (
    "## Verdict\n\n**Verdict**: `REJECTED` · **Date**: 2026-12-23 · **Committee session**: `1234abcd` · "
    "**Meeting**: `meeting#7`\n\n**Blockers**: B1\n\n**Owner decision**: waived\n\n"
    "**Waiver**: 2026-12-23 · B1 · corrected in the same PR and checked by the owner\n"
)
VERDICT_REJECTED_INCOMPLETE = VERDICT_REJECTED_WAIVED.replace(
    "**Waiver**: 2026-12-23 · B1 · corrected in the same PR and checked by the owner", "**Waiver**: 2026-12-23 · B1 ·"
)
VERDICT_INCONCLUSIVE = VERDICT_PASSED.replace("`PASSED`", "`INCONCLUSIVE`")
VERDICT_REJECTED = VERDICT_REJECTED_WAIVED.replace(
    "**Waiver**: 2026-12-23 · B1 · corrected in the same PR and checked by the owner", "**Waiver**:"
)


def dossier(above: str, verdict: str = VERDICT_PASSED, story: str = STORY) -> str:
    # A quoted "## Verdict" inside the text must not move the verdict block.
    return (
        f"# Dossier\n\n**Story**: `{story}` · **wp**: `wp#1`\n\n{above}\n\n"
        '```yaml\ndossier_sha256: "x"  # digest before its "## Verdict" heading\n```\n\n'
        f"{verdict}"
    )


def digest(text: str) -> str:
    return guardrails.dossier_digest(POLICY, text)


@dataclasses.dataclass
class FakeRepo:
    files: dict[str, dict[str, str]]
    ancestors: dict[str, set[str]]
    later_changes: list[str]
    merge_commits: list[str]
    pr_changes: list[Change]

    def show(self, rev: str, path: str) -> str | None:
        return self.files.get(rev, {}).get(path)

    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
        return ancestor == descendant or ancestor in self.ancestors.get(descendant, set())

    def changed_files(self, old: str, new: str) -> list[str]:
        assert (old, new) == (REVIEWED, HEAD)
        return list(self.later_changes)

    def merges(self, old: str, new: str) -> list[str]:
        return list(self.merge_commits)

    def changes(self, base: str, head: str) -> list[Change]:
        return list(self.pr_changes)


def evidence(**overrides: str) -> str:
    fields = {
        "session_id": '"1234abcd"',
        "review_type": "pr_review",
        "story_id": STORY,
        "reviewed_base_sha": f'"{BASE}"',
        "reviewed_head_sha": f'"{REVIEWED}"',
        "dossier": PR_DOSSIER,
        "dossier_sha256": f'"{digest(dossier("PR review text"))}"',
        "verdict": "PASSED",
        "reviewed_at": '"2026-12-23T10:00:00Z"',
    }
    fields.update(overrides)
    lines = "\n".join(f"  {k}: {v}" for k, v in fields.items() if v != "__drop__")
    return f"```yaml\ncommittee_review:\n{lines}\n```\n"


def body(evidence_block: str | None = None, extra: str = "") -> str:
    block = evidence() if evidence_block is None else evidence_block
    return (
        f"Story: {STORY}\nCloses #3\nPlan: {PLAN}\n\n## Summary\n\nA change.\n{extra}\n"
        f"## Committee review\n\n{block}"
    )


@dataclasses.dataclass
class Scenario:
    title: str = f"feat({STORY}): add the evaluator"
    body: str = dataclasses.field(default_factory=body)
    labels: tuple[str, ...] = ()
    plan_head: str = dataclasses.field(default_factory=lambda: dossier("Plan text"))
    plan_base: str | None = None
    plan_reviewed: str | None = None
    pr_dossier_head: str = dataclasses.field(default_factory=lambda: dossier("PR review text"))
    pr_dossier_reviewed: str | None = dataclasses.field(default_factory=lambda: dossier("PR review text"))
    extra_changes: list[Change] = dataclasses.field(default_factory=list)
    later_changes: list[str] = dataclasses.field(default_factory=lambda: [PR_DOSSIER])
    merge_commits: list[str] = dataclasses.field(default_factory=list)
    reviewed_is_ancestor: bool = True
    policy_base: str | None = POLICY_TEXT
    policy_head: str = POLICY_TEXT

    def run(self) -> dict[str, guardrails.Result]:
        plan_reviewed = self.plan_head if self.plan_reviewed is None else self.plan_reviewed
        files = {
            BASE: {POLICY_FILE: self.policy_base} if self.policy_base is not None else {},
            REVIEWED: {PLAN: plan_reviewed, POLICY_FILE: self.policy_head},
            HEAD: {PLAN: self.plan_head, PR_DOSSIER: self.pr_dossier_head, POLICY_FILE: self.policy_head},
        }
        if self.plan_base is not None:
            files[BASE][PLAN] = self.plan_base
        if self.pr_dossier_reviewed is not None:
            files[REVIEWED][PR_DOSSIER] = self.pr_dossier_reviewed
        changes = [
            Change("A", "src/areopagus/engine/verdict.py"),
            Change("A", PLAN),
            Change("A", PR_DOSSIER),
            *self.extra_changes,
        ]
        repo = FakeRepo(
            files=files,
            ancestors={HEAD: {REVIEWED, BASE} if self.reviewed_is_ancestor else {BASE}, REVIEWED: {BASE}},
            later_changes=self.later_changes,
            merge_commits=self.merge_commits,
            pr_changes=changes,
        )
        pr = PullRequest(self.title, self.body, self.labels, BASE, HEAD)
        return {r.rule: r for r in guardrails.evaluate(POLICY, pr, repo)}


def failing(results: dict[str, guardrails.Result]) -> set[str]:
    return {rule for rule, result in results.items() if not result.ok}


class RulesTest(unittest.TestCase):
    def assertOnlyFails(self, scenario: Scenario, rule: str, fragment: str = "") -> None:
        results = scenario.run()
        self.assertEqual(failing(results), {rule}, {k: v.detail for k, v in results.items()})
        self.assertIn(fragment, results[rule].detail)

    def test_valid_pr_passes_every_rule(self) -> None:
        results = Scenario().run()
        self.assertEqual(failing(results), set(), {k: v.detail for k, v in results.items()})

    # G1 -------------------------------------------------------------------
    def test_g1_title_without_story(self) -> None:
        self.assertOnlyFails(Scenario(title="feat: add the evaluator"), "G1")

    def test_g1_malformed_title(self) -> None:
        self.assertOnlyFails(Scenario(title=f"Add the evaluator {STORY}"), "G1")

    def test_g1_exempt_label_allows_title_without_story(self) -> None:
        results = Scenario(title="docs: fix a typo", labels=("docs",)).run()
        self.assertTrue(results["G1"].ok)
        self.assertTrue(results["G2"].ok)

    def test_g1_exempt_label_still_needs_conventional_title(self) -> None:
        results = Scenario(title="fix a typo", labels=("trivial",)).run()
        self.assertFalse(results["G1"].ok)

    def test_removing_exemption_label_fails_again(self) -> None:
        self.assertTrue(Scenario(title="chore: tidy", labels=("chore",)).run()["G1"].ok)
        self.assertFalse(Scenario(title="chore: tidy", labels=()).run()["G1"].ok)

    # G2 -------------------------------------------------------------------
    def test_g2_story_line_missing(self) -> None:
        self.assertOnlyFails(Scenario(body=body().replace(f"Story: {STORY}\n", "")), "G2")

    def test_g2_story_line_differs(self) -> None:
        self.assertOnlyFails(Scenario(body=body().replace(f"Story: {STORY}", "Story: CVN-N017-EA-S02")), "G2")

    def test_g2_issue_reference_missing(self) -> None:
        self.assertOnlyFails(Scenario(body=body().replace("Closes #3", "")), "G2", "Closes")

    def test_g2_refs_is_accepted(self) -> None:
        self.assertTrue(Scenario(body=body().replace("Closes #3", "Refs #3")).run()["G2"].ok)

    # G3 -------------------------------------------------------------------
    def test_g3_no_plan_line(self) -> None:
        self.assertOnlyFails(Scenario(body=body().replace(f"Plan: {PLAN}\n", "")), "G3")

    def test_g3_plan_of_another_story(self) -> None:
        self.assertOnlyFails(Scenario(plan_head=dossier("Plan text", story="CVN-N017-EA-S02")), "G3", "Story")

    def test_g3_rejected_without_waiver(self) -> None:
        self.assertOnlyFails(Scenario(plan_head=dossier("Plan text", VERDICT_REJECTED)), "G3", "waiver")

    def test_g3_inconclusive_without_waiver(self) -> None:
        self.assertOnlyFails(Scenario(plan_head=dossier("Plan text", VERDICT_INCONCLUSIVE)), "G3", "waiver")

    def test_g3_incomplete_waiver(self) -> None:
        self.assertOnlyFails(Scenario(plan_head=dossier("Plan text", VERDICT_REJECTED_INCOMPLETE)), "G3", "waiver")

    def test_g3_placeholder_verdict_is_not_a_verdict(self) -> None:
        template = (
            "## Verdict\n\n**Verdict**: `PASSED | REJECTED | INCONCLUSIVE` · **Date**: YYYY-MM-DD\n\n"
            "**Blockers**:\n\n**Owner decision**:\n\n**Waiver**:\n"
        )
        self.assertOnlyFails(Scenario(plan_head=dossier("Plan text", template)), "G3", "no verdict")

    def test_g3_rejected_with_complete_waiver_passes(self) -> None:
        self.assertTrue(Scenario(plan_head=dossier("Plan text", VERDICT_REJECTED_WAIVED)).run()["G3"].ok)

    def test_g3_waiver_in_another_dossier_does_not_count(self) -> None:
        scenario = Scenario(
            plan_head=dossier("Plan text", VERDICT_REJECTED),
            pr_dossier_head=dossier("PR review text", VERDICT_REJECTED_WAIVED),
            pr_dossier_reviewed=dossier("PR review text", VERDICT_PASSED),
        )
        self.assertFalse(scenario.run()["G3"].ok)

    def test_g3_plan_already_on_base_passes(self) -> None:
        text = dossier("Plan text")
        results = Scenario(plan_head=text, plan_base=text, body=body()).run()
        self.assertTrue(results["G3"].ok)
        self.assertIn("base branch", results["G3"].detail)

    def test_g3_plan_changed_above_verdict_after_review(self) -> None:
        scenario = Scenario(plan_reviewed=dossier("Reviewed plan"), plan_head=dossier("Edited plan"))
        self.assertFalse(scenario.run()["G3"].ok)

    def test_g3_plan_verdict_written_after_review_passes(self) -> None:
        scenario = Scenario(
            plan_reviewed=dossier("Plan text", "## Verdict\n\n**Verdict**:\n"),
            plan_head=dossier("Plan text", VERDICT_PASSED),
        )
        self.assertTrue(scenario.run()["G3"].ok)

    def test_g3_not_applicable_without_code_path(self) -> None:
        repo = FakeRepo({}, {}, [], [], [Change("M", "documentation/x.md")])
        pr = PullRequest(f"docs({STORY}): x", f"Story: {STORY}\nRefs #3\n", (), BASE, HEAD)
        results = {r.rule: r for r in guardrails.evaluate(POLICY, pr, repo)}
        self.assertEqual(failing(results), set())

    # G4 -------------------------------------------------------------------
    def test_g4_adr_without_index_and_context(self) -> None:
        scenario = Scenario(extra_changes=[Change("A", "documentation/adr/A0018-new.md")])
        self.assertOnlyFails(scenario, "G4", "index.md")

    def test_g4_adr_rename_and_delete_count(self) -> None:
        for change in (
            Change("R", "documentation/adr/A0018-new.md", "documentation/adr/A0017-old.md"),
            Change("D", "documentation/adr/A0017-old.md"),
        ):
            with self.subTest(status=change.status):
                self.assertFalse(Scenario(extra_changes=[change]).run()["G4"].ok)

    def test_g4_adr_with_companions_passes(self) -> None:
        scenario = Scenario(
            extra_changes=[
                Change("A", "documentation/adr/A0018-new.md"),
                Change("M", "documentation/adr/index.md"),
                Change("M", "documentation/process/COMMITTEE_CONTEXT.md"),
            ]
        )
        self.assertTrue(scenario.run()["G4"].ok)

    def test_g4_dependency_list_change_without_adr(self) -> None:
        changed = POLICY_TEXT.replace('  "hypothesis",\n', '  "hypothesis",\n  "requests",\n')
        self.assertNotEqual(changed, POLICY_TEXT)
        scenario = Scenario(policy_head=changed, extra_changes=[Change("M", POLICY_FILE)])
        self.assertOnlyFails(scenario, "G4", "dependencies")

    def test_g4_dependency_list_change_with_adr_passes(self) -> None:
        changed = POLICY_TEXT.replace('  "hypothesis",\n', '  "hypothesis",\n  "requests",\n')
        scenario = Scenario(
            policy_head=changed,
            extra_changes=[
                Change("M", POLICY_FILE),
                Change("M", "documentation/adr/A0006-x.md"),
                Change("M", "documentation/adr/index.md"),
                Change("M", "documentation/process/COMMITTEE_CONTEXT.md"),
            ],
        )
        self.assertTrue(scenario.run()["G4"].ok)

    # G5: evidence-block defects, one by one -------------------------------
    def test_g5_evidence_missing(self) -> None:
        self.assertIn("G5", failing(Scenario(body=body(evidence_block="")).run()))

    def test_g5_removing_evidence_after_green_fails(self) -> None:
        self.assertTrue(Scenario().run()["G5"].ok)
        self.assertFalse(Scenario(body=body(evidence_block="")).run()["G5"].ok)

    def test_g5_evidence_in_html_comment_is_ignored(self) -> None:
        self.assertFalse(Scenario(body=body(evidence_block=f"<!--\n{evidence()}-->\n")).run()["G5"].ok)

    def test_g5_evidence_defects(self) -> None:
        defects = {
            "malformed session_id": evidence(session_id='"xyz"'),
            "missing field": evidence(reviewed_at="__drop__"),
            "unknown field": evidence(extra="1"),
            "wrong review_type": evidence(review_type="plan_review"),
            "wrong story_id": evidence(story_id="CVN-N017-EA-S02"),
            "short sha": evidence(reviewed_head_sha='"abc123"'),
            "digest mismatch": evidence(dossier_sha256='"' + "0" * 64 + '"'),
            "dossier outside reviews": evidence(dossier="documentation/x.md"),
            "two blocks": evidence() + "\n" + evidence(),
        }
        for name, block in defects.items():
            with self.subTest(defect=name):
                self.assertFalse(Scenario(body=body(evidence_block=block)).run()["G5"].ok)

    def test_g5_reviewed_head_not_ancestor(self) -> None:
        self.assertIn("G5", failing(Scenario(reviewed_is_ancestor=False).run()))

    def test_g5_code_change_after_review(self) -> None:
        scenario = Scenario(later_changes=[PR_DOSSIER, "src/areopagus/engine/verdict.py"])
        self.assertOnlyFails(scenario, "G5", "after the reviewed commit")

    def test_g5_other_dossier_change_after_review(self) -> None:
        scenario = Scenario(later_changes=[PR_DOSSIER, "documentation/reviews/other.md"])
        self.assertOnlyFails(scenario, "G5", "after the reviewed commit")

    def test_g5_dossier_text_changed_above_verdict(self) -> None:
        scenario = Scenario(
            pr_dossier_head=dossier("PR review text, edited"),
            body=body(evidence(dossier_sha256=f'"{digest(dossier("PR review text, edited"))}"')),
        )
        self.assertOnlyFails(scenario, "G5", "above its verdict heading")

    def test_g5_merge_from_base_after_review(self) -> None:
        self.assertOnlyFails(Scenario(merge_commits=["e" * 40]), "G5", "merge commit")

    def test_g5_rejected_without_waiver(self) -> None:
        scenario = Scenario(
            pr_dossier_head=dossier("PR review text", VERDICT_REJECTED),
            body=body(evidence(verdict="REJECTED")),
        )
        self.assertOnlyFails(scenario, "G5", "waiver")

    def test_g5_inconclusive_without_waiver(self) -> None:
        scenario = Scenario(
            pr_dossier_head=dossier("PR review text", VERDICT_INCONCLUSIVE),
            body=body(evidence(verdict="INCONCLUSIVE")),
        )
        self.assertOnlyFails(scenario, "G5", "waiver")

    def test_g5_rejected_with_waiver_passes(self) -> None:
        scenario = Scenario(
            pr_dossier_head=dossier("PR review text", VERDICT_REJECTED_WAIVED),
            body=body(evidence(verdict="REJECTED")),
        )
        self.assertTrue(scenario.run()["G5"].ok)

    def test_g5_verdict_differs_from_dossier(self) -> None:
        scenario = Scenario(body=body(evidence(verdict="REJECTED")))
        self.assertFalse(scenario.run()["G5"].ok)

    def test_g5_not_applicable_without_sensitive_path(self) -> None:
        repo = FakeRepo({}, {}, [], [], [Change("M", "tests/unit/test_x.py")])
        pr = PullRequest(f"test({STORY}): x", f"Story: {STORY}\nRefs #3\n", (), BASE, HEAD)
        self.assertTrue({r.rule: r for r in guardrails.evaluate(POLICY, pr, repo)}["G5"].ok)

    # G6 -------------------------------------------------------------------
    def test_g6_dependency_change_without_section(self) -> None:
        self.assertOnlyFails(Scenario(extra_changes=[Change("A", "pyproject.toml")]), "G6")

    def test_g6_empty_section(self) -> None:
        scenario = Scenario(
            extra_changes=[Change("M", "uv.lock")],
            body=body(extra="\n## Dependencies\n\n<!-- guidance only -->\n"),
        )
        self.assertOnlyFails(scenario, "G6")

    def test_g6_with_section_passes(self) -> None:
        scenario = Scenario(
            extra_changes=[Change("M", "uv.lock")],
            body=body(extra="\n## Dependencies\n\nBump x for a security fix; changelog read.\n"),
        )
        self.assertTrue(scenario.run()["G6"].ok)

    # Exemption labels never touch G3-G6 -----------------------------------
    def test_exemption_labels_leave_g3_to_g6_unchanged(self) -> None:
        broken = Scenario(
            body="Plan: documentation/reviews/missing.md\n",
            extra_changes=[Change("A", "documentation/adr/A0018-new.md"), Change("A", "pyproject.toml")],
        )
        reference = broken.run()
        self.assertTrue(all(not reference[r].ok for r in ("G3", "G4", "G5", "G6")))
        for label in POLICY["rules"]["exemption_labels"]:
            with self.subTest(label=label):
                labelled = dataclasses.replace(broken, labels=(label,)).run()
                for rule in ("G3", "G4", "G5", "G6"):
                    self.assertEqual(labelled[rule], reference[rule])
        self.assertEqual(POLICY["rules"]["exempt_rules"], ["G1", "G2"])


class DigestTest(unittest.TestCase):
    def test_digest_is_text_before_last_verdict_heading(self) -> None:
        text = dossier("Body")
        above = text[: text.rindex("## Verdict\n")]
        self.assertEqual(digest(text), hashlib.sha256(above.encode("utf-8")).hexdigest())

    def test_verdict_block_change_keeps_digest(self) -> None:
        self.assertEqual(digest(dossier("Body", VERDICT_PASSED)), digest(dossier("Body", VERDICT_REJECTED_WAIVED)))


@unittest.skipUnless(shutil.which("git"), "git not installed")
class GitRepoIntegrationTest(unittest.TestCase):
    """The evidence check against a real git history."""

    def git(self, *args: str) -> str:
        env = {
            **os.environ,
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
        return subprocess.run(
            ["git", *args], cwd=self.dir, env=env, capture_output=True, text=True, check=True
        ).stdout.strip()

    def write(self, rel: str, text: str) -> None:
        path = Path(self.dir) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def setUp(self) -> None:
        self.dir = tempfile.mkdtemp()
        self.git("init", "-q", "-b", "main")
        self.write("README.md", "x\n")
        self.base = self.commit("base")
        self.git("checkout", "-q", "-b", "feature")
        self.write("src/areopagus/engine/verdict.py", "RULE = 1\n")
        self.write(PLAN, dossier("Plan text"))
        self.write(PR_DOSSIER, dossier("PR review text", "## Verdict\n\n**Verdict**:\n"))
        self.reviewed = self.commit("change")
        self.write(PR_DOSSIER, dossier("PR review text", VERDICT_PASSED))
        self.head = self.commit("verdict")

    def tearDown(self) -> None:
        shutil.rmtree(self.dir)

    def evaluate(self, head: str) -> dict[str, guardrails.Result]:
        block = evidence(
            reviewed_base_sha=f'"{self.base}"',
            reviewed_head_sha=f'"{self.reviewed}"',
            dossier_sha256=f'"{digest(dossier("PR review text"))}"',
        )
        pr = PullRequest(f"feat({STORY}): x", body(block), (), self.base, head)
        return {r.rule: r for r in guardrails.evaluate(POLICY, pr, guardrails.GitRepo(Path(self.dir)))}

    def test_verdict_written_after_review_passes(self) -> None:
        results = self.evaluate(self.head)
        self.assertTrue(results["G3"].ok, results["G3"].detail)
        self.assertTrue(results["G5"].ok, results["G5"].detail)

    def test_code_change_after_review_fails(self) -> None:
        self.write("src/areopagus/engine/verdict.py", "RULE = 2\n")
        self.assertFalse(self.evaluate(self.commit("sneak"))["G5"].ok)

    def test_merge_from_base_after_review_fails(self) -> None:
        self.git("checkout", "-q", "main")
        self.write("OTHER.md", "y\n")
        self.commit("main moves")
        self.git("checkout", "-q", "feature")
        self.git("merge", "-q", "--no-edit", "main")
        result = self.evaluate(self.git("rev-parse", "HEAD"))["G5"]
        self.assertFalse(result.ok)
        self.assertIn("merge commit", result.detail)

    def test_rename_counts_old_and_new_paths(self) -> None:
        self.write("documentation/adr/A0001-x.md", "a\n" * 20)
        base = self.commit("adr")
        self.git("mv", "documentation/adr/A0001-x.md", "documentation/notes.md")
        head = self.commit("rename")
        changes = guardrails.GitRepo(Path(self.dir)).changes(base, head)
        self.assertIn("documentation/adr/A0001-x.md", guardrails.changed_paths(changes))
        self.assertIn("documentation/notes.md", guardrails.changed_paths(changes))


if __name__ == "__main__":
    unittest.main()
