"""The guardrail gate (A2 plan §3.3.2, §7 T01-T05, §13 C1 T17, C9 T21).

Stub evaluators are committed in temporary git repositories, so that each test goes
through the gate's real extraction (``git archive``) and subprocess call. Each stub
checks that it was called with A1's interface only.
"""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import guardrails_gate

ROOT = Path(__file__).resolve().parents[2]
A1_COMMIT = "40194c95b1d33185006706ad63598267adb45293"  # Story A1 merge commit, not a secret  # pragma: allowlist secret

STUB = '''import os, sys, time
args = sys.argv[1:]
if len(args) != 4 or args[0] != "--policy" or args[2] != "--repo":
    print("stub=bad_interface"); sys.exit(5)
if not all(name in os.environ for name in ("PR_TITLE", "BASE_SHA", "HEAD_SHA")):
    print("stub=missing_env"); sys.exit(6)
print("stub={name}")
behaviour = "{behaviour}"
RULES = ["G1", "G2", "G3", "G4", "G5", "G6"]
def emit(rules, failing=()):
    for rule in rules:
        print(f'guardrail={{rule}} result={{"fail" if rule in failing else "pass"}} detail="x"')
if behaviour == "pass":
    emit(RULES); sys.exit(0)
if behaviour == "fail":
    emit(RULES, failing=("G5",)); sys.exit(1)
if behaviour == "only_g1":
    emit(["G1"]); sys.exit(0)
if behaviour == "missing_g5":
    emit(["G1", "G2", "G3", "G4", "G6"]); sys.exit(0)
if behaviour == "unknown":
    emit(RULES + ["G7"]); sys.exit(0)
if behaviour == "duplicate":
    emit(RULES + ["G3"]); sys.exit(0)
if behaviour == "malformed":
    emit(RULES); print("guardrail=G6 result=maybe"); sys.exit(0)
if behaviour == "fail_exit0":
    emit(RULES, failing=("G2",)); sys.exit(0)
if behaviour == "exit2":
    print("event=guardrails_refused reason=missing_input"); sys.exit(2)
if behaviour == "exit3":
    sys.exit(3)
if behaviour == "crash":
    raise RuntimeError("boom")
if behaviour == "sleep":
    time.sleep(30)
if behaviour == "silent0":
    sys.exit(0)
'''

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


def quiet(fn, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        result = fn(*args, **kwargs)
    return result, out.getvalue()


@unittest.skipUnless(shutil.which("git"), "git not installed")
class StubRepo(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = Path(tempfile.mkdtemp())
        self.git("init", "-q", "-b", "main")

    def tearDown(self) -> None:
        shutil.rmtree(self.dir)

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.dir, env={**os.environ, **GIT_ENV}, capture_output=True, text=True, check=True
        ).stdout.strip()

    def commit_stub(self, name: str, behaviour: str, policy: bool = True, evaluator: bool = True) -> str:
        for rel in ("scripts/guardrails.py", ".github/guardrails/policy.toml"):
            (self.dir / rel).unlink(missing_ok=True)
        (self.dir / "scripts").mkdir(exist_ok=True)
        (self.dir / ".github/guardrails").mkdir(parents=True, exist_ok=True)
        (self.dir / "scripts/README").write_text(name, encoding="utf-8")
        if evaluator:
            (self.dir / "scripts/guardrails.py").write_text(STUB.format(name=name, behaviour=behaviour), encoding="utf-8")
        if policy:
            (self.dir / ".github/guardrails/policy.toml").write_text(f"# {name}\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", name)
        return self.git("rev-parse", "HEAD")

    def run_gate(self, base: str, head: str, timeout: float = 20, **extra: str):
        env = {**os.environ, "PR_TITLE": "t", "PR_BODY": "", "PR_LABELS": "[]", "BASE_SHA": base, "HEAD_SHA": head, **extra}
        env.pop("GITHUB_SHA", None)
        env.update(extra)
        (passed, evaluations), out = quiet(guardrails_gate.gate, self.dir, env, timeout)
        return passed, {ev.side: ev for ev in evaluations}, out

    def pair(self, applicable: str, candidate: str, **kwargs):
        base = self.commit_stub("applicable", applicable)
        head = self.commit_stub("candidate", candidate)
        return self.run_gate(base, head, **kwargs)


class GateMatrixTest(StubRepo):
    """T02-T04: only PASS x PASS passes; FAIL or ERROR on either side fails."""

    def test_t02_pass_pass(self) -> None:
        passed, ev, out = self.pair("pass", "pass")
        self.assertTrue(passed, out)
        self.assertEqual((ev["applicable"].outcome, ev["candidate"].outcome), ("PASS", "PASS"))
        self.assertIn("gate=guardrails result=PASS", out)

    def test_t03_any_fail(self) -> None:
        for applicable, candidate in (("pass", "fail"), ("fail", "pass"), ("fail", "fail")):
            with self.subTest(applicable=applicable, candidate=candidate):
                passed, ev, out = self.pair(applicable, candidate)
                self.assertFalse(passed)
                self.assertIn("gate=guardrails result=FAIL", out)
                self.assertIn("FAIL", (ev["applicable"].outcome, ev["candidate"].outcome))

    def test_t04_any_error(self) -> None:
        cases = [("exit2", "pass"), ("pass", "exit2"), ("exit3", "pass"), ("pass", "crash"),
                 ("silent0", "pass"), ("pass", "silent0"), ("crash", "exit3")]
        for applicable, candidate in cases:
            with self.subTest(applicable=applicable, candidate=candidate):
                passed, ev, out = self.pair(applicable, candidate)
                self.assertFalse(passed)
                self.assertIn("ERROR", (ev["applicable"].outcome, ev["candidate"].outcome), out)

    def test_t04_crash_is_error_not_fail(self) -> None:
        _, ev, _ = self.pair("pass", "crash")
        self.assertEqual(ev["candidate"].outcome, "ERROR")

    def test_t04_timeout(self) -> None:
        passed, ev, out = self.pair("sleep", "pass", timeout=1)
        self.assertFalse(passed)
        self.assertEqual((ev["applicable"].outcome, ev["applicable"].reason), ("ERROR", "timeout"))

    def test_t04_missing_evaluator(self) -> None:
        base = self.commit_stub("applicable", "pass", evaluator=False)
        head = self.commit_stub("candidate", "pass")
        passed, ev, _ = self.run_gate(base, head)
        self.assertFalse(passed)
        self.assertEqual(ev["applicable"].reason, "no_applicable_evaluator")

    def test_b1_incomplete_or_invalid_result_set_is_error(self) -> None:
        cases = {"only_g1": "incomplete_results", "missing_g5": "incomplete_results", "unknown": "unknown_rule",
                 "duplicate": "duplicate_rule", "malformed": "malformed_result", "fail_exit0": "inconsistent_output"}
        for behaviour, reason in cases.items():
            for side in ("applicable", "candidate"):
                with self.subTest(behaviour=behaviour, side=side):
                    pair = (behaviour, "pass") if side == "applicable" else ("pass", behaviour)
                    passed, ev, out = self.pair(*pair)
                    self.assertFalse(passed)
                    self.assertEqual((ev[side].outcome, ev[side].reason), ("ERROR", reason), out)

    def test_b1_classify(self) -> None:
        full = "".join(f'guardrail=G{n} result=pass detail="x"\n' for n in range(1, 7))
        self.assertEqual(guardrails_gate.classify(0, full), ("PASS", ""))
        self.assertEqual(guardrails_gate.classify(0, 'guardrail=G1 result=pass detail="x"\n')[0], "ERROR")
        self.assertEqual(guardrails_gate.classify(0, "")[0], "ERROR")
        self.assertEqual(guardrails_gate.classify(1, full)[0], "ERROR")
        self.assertEqual(guardrails_gate.classify(2, full)[0], "ERROR")

    def test_m1_combine_requires_exactly_both_sides(self) -> None:
        self.assertTrue(guardrails_gate.combine([("applicable", "PASS"), ("candidate", "PASS")]))
        for evaluations in ([("applicable", "PASS")], [], [("candidate", "PASS"), ("candidate", "PASS")],
                            [("applicable", "PASS"), ("candidate", "FAIL")],
                            [("applicable", "PASS"), ("candidate", "PASS"), ("candidate", "PASS")],
                            [("applicable", "ERROR"), ("candidate", "PASS")]):
            with self.subTest(evaluations=evaluations):
                self.assertFalse(guardrails_gate.combine(evaluations))

    def test_m2_extraction_timeout(self) -> None:
        head = self.commit_stub("candidate", "pass")
        with tempfile.TemporaryDirectory() as tmp:
            ev = guardrails_gate.run_evaluation("applicable", head, self.dir, {"PR_TITLE": "t"}, Path(tmp), 0.000001)
        self.assertEqual((ev.outcome, ev.reason), ("ERROR", "extraction_timeout"))


class GateInputTest(StubRepo):
    def test_t05_base_without_policy(self) -> None:
        base = self.commit_stub("applicable", "pass", policy=False)
        head = self.commit_stub("candidate", "pass")
        passed, ev, out = self.run_gate(base, head)
        self.assertFalse(passed)
        self.assertEqual(ev["applicable"].reason, "no_applicable_policy")
        self.assertIn("event=guardrails_refused reason=no_applicable_policy", out)

    def test_t05_base_without_the_directories(self) -> None:
        (self.dir / "README.md").write_text("x\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "bare")
        base = self.git("rev-parse", "HEAD")
        head = self.commit_stub("candidate", "pass")
        passed, ev, _ = self.run_gate(base, head)
        self.assertFalse(passed)
        self.assertEqual(ev["applicable"].reason, "no_applicable_policy")

    def test_short_or_missing_sha_refused(self) -> None:
        head = self.commit_stub("candidate", "pass")
        passed, _, out = self.run_gate(head[:7], head)
        self.assertFalse(passed)
        self.assertIn("reason=sha_not_full", out)

    def test_t17_each_side_from_its_own_commit(self) -> None:
        """BASE_SHA, HEAD_SHA and the synthetic merge commit (GITHUB_SHA) all differ;
        the checked-out tree is the merge commit's, and neither side may use it."""
        base = self.commit_stub("applicable", "pass")
        head = self.commit_stub("candidate", "pass")
        merge = self.commit_stub("merge", "fail")  # checked out, like GITHUB_SHA on pull_request
        passed, ev, out = self.run_gate(base, head, GITHUB_SHA=merge)
        self.assertTrue(passed, out)
        self.assertEqual((ev["applicable"].sha, ev["candidate"].sha), (base, head))
        self.assertIn("stub=applicable", ev["applicable"].stdout)
        self.assertIn("stub=candidate", ev["candidate"].stdout)
        self.assertNotIn("stub=merge", out)
        self.assertIn(f"evaluation=applicable sha={base} outcome=PASS", out)
        self.assertIn(f"evaluation=candidate sha={head} outcome=PASS", out)

    def test_t17_merge_commit_as_head_refused(self) -> None:
        base = self.commit_stub("applicable", "pass")
        merge = self.commit_stub("merge", "pass")
        passed, _, out = self.run_gate(base, merge, GITHUB_SHA=merge)
        self.assertFalse(passed)
        self.assertIn("reason=merge_commit_used", out)


class SummaryTest(StubRepo):
    def test_t21_summary_failure_keeps_the_result(self) -> None:
        base = self.commit_stub("applicable", "pass")
        head = self.commit_stub("candidate", "pass")
        unwritable = str(self.dir / "no-such-dir" / "summary.md")
        env = {"PR_TITLE": "t", "PR_BODY": "", "PR_LABELS": "[]", "BASE_SHA": base, "HEAD_SHA": head,
               "GITHUB_STEP_SUMMARY": unwritable}
        saved = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        try:
            code, out = quiet(guardrails_gate.main, ["--repo", str(self.dir)])
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        self.assertEqual(code, 0, out)
        self.assertIn("event=guardrails_summary_failed", out)

    def test_summary_written(self) -> None:
        base = self.commit_stub("applicable", "pass")
        head = self.commit_stub("candidate", "fail")
        _, evaluations = quiet(guardrails_gate.gate, self.dir, {"PR_TITLE": "t", "BASE_SHA": base, "HEAD_SHA": head}, 20)[0]
        path = self.dir / "summary.md"
        guardrails_gate.write_summary(str(path), evaluations, False)
        text = path.read_text(encoding="utf-8")
        self.assertIn("### applicable", text)
        self.assertIn("| G5 | **fail** |", text)

    def test_m4_cell_escaping(self) -> None:
        self.assertEqual(guardrails_gate._cell("a|b\nc<d"), "a\\|b c&lt;d")


@unittest.skipUnless(shutil.which("git"), "git not installed")
class A1CompatibilityTest(unittest.TestCase):
    """T01: the gate runs A1's real evaluator and policy, extracted from the A1 commit,
    with the workflow's arguments. It must answer 0 or 1, never 2."""

    def setUp(self) -> None:
        found = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{A1_COMMIT}^{{commit}}"], capture_output=True)
        if found.returncode != 0:
            self.fail(f"A1 commit {A1_COMMIT} not in this clone (CI needs fetch-depth: 0)")

    def gate(self, base: str, head: str, title: str, body: str):
        env = {"PR_TITLE": title, "PR_BODY": body, "PR_LABELS": "[]", "BASE_SHA": base, "HEAD_SHA": head,
               "PATH": os.environ.get("PATH", "")}
        (passed, evaluations), out = quiet(guardrails_gate.gate, ROOT, env, 60)
        return passed, {ev.side: ev for ev in evaluations}, out

    def test_t01_passing_pr(self) -> None:
        passed, ev, out = self.gate(A1_COMMIT, A1_COMMIT, "docs(CVN-N017-EA-S02): note", "Story: CVN-N017-EA-S02\nRefs #4\n")
        self.assertTrue(passed, out)
        for side in ("applicable", "candidate"):
            self.assertEqual(ev[side].exit_code, 0, out)
            self.assertEqual(len(ev[side].results()), 6, out)

    def test_t01_failing_pr(self) -> None:
        passed, ev, out = self.gate(A1_COMMIT, A1_COMMIT, "docs(CVN-N017-EA-S02): note", "No Story line.\n")
        self.assertFalse(passed)
        for side in ("applicable", "candidate"):
            self.assertEqual((ev[side].exit_code, ev[side].outcome), (1, "FAIL"), out)
        failing = {rule for rule, result, _ in ev["applicable"].results() if result == "fail"}
        self.assertEqual(failing, {"G2"})

    def test_t01_missing_input_is_error(self) -> None:
        env = {"PR_TITLE": "t", "BASE_SHA": A1_COMMIT, "HEAD_SHA": A1_COMMIT, "PATH": os.environ.get("PATH", "")}
        with tempfile.TemporaryDirectory() as tmp:
            ev, = [guardrails_gate.run_evaluation("applicable", A1_COMMIT, ROOT, {**env, "PR_LABELS": "not json"}, Path(tmp), 60)]
        self.assertEqual((ev.exit_code, ev.outcome), (2, "ERROR"))

if __name__ == "__main__":
    unittest.main()
