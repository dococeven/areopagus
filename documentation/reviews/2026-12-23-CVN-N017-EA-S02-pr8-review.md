# PR review — `CVN-N017-EA-S02` — PR #8 — disable git auto maintenance in test repositories

**Story**: `CVN-N017-EA-S02` · **PR**: #8 · **Plan**: `documentation/reviews/2026-12-23-CVN-N017-EA-S02-github-governance-plan.md` · **Date**: 2026-12-23
**Reviewed base**: `b289a95bdb621b502ee44222e4d9c5856198e9ba` · **Reviewed code head**: `e10c889e3aeedaf64cad3d2f4c643516e3237f1d`; this dossier is added by the next commit, which is the reviewed head of the evidence block (the PR head commit, not the synthetic merge commit)

> Self-contained and public (A0012 invariant 4). The text above `## Verdict` is digested into the `committee_review` evidence block (`dossier_sha256`): after the review, only the verdict block may change. Any other change, a new commit, a merge from the base branch or a rebase invalidates the evidence and needs a new review.

## 1. What changed

A flaky test was found on PR #7 (Story A2). `git commit` in the tests' temporary repositories may start `git maintenance run --auto` in the background. Its `maintenance.lock` file raced the tests' `tearDown` (`shutil.rmtree`): `repo-hygiene` failed once with `FileNotFoundError: [Errno 2] No such file or directory: 'maintenance.lock'` in `test_gate.GateInputTest.test_short_or_missing_sha_refused`, then passed on a rerun of the same commit.

The git environments used by the tests that create temporary repositories (`scripts/tests/test_gate.py`, `scripts/tests/test_selfjudge.py`, `scripts/tests/test_rules.py`) now set two configuration values through git's environment configuration (`GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_<n>`, `GIT_CONFIG_VALUE_<n>`): `maintenance.auto=false` and `gc.auto=0`. No script, workflow, policy or setting changes, and no test assertion changes.

## 2. Sensitive paths touched

| Path | Control |
|---|---|
| `scripts/tests/test_gate.py`, `scripts/tests/test_selfjudge.py`, `scripts/tests/test_rules.py` | G5 (this review); `script_tests` in `repo-hygiene` |

No path of the owner checklist for control files (`documentation/process/GITHUB_SETUP.md`) changes. No `code` path changes, so G3 does not apply.

## 3. Conformance to the plan

| Plan item | Where in the diff | Status |
|---|---|---|
| Test reliability of T01–T22 (§7) | the three test files | correction; no change of what is tested |

## 4. Tests and evidence

- Local: `python3 -m unittest discover -s scripts/tests -t .` — 114 tests, all pass; `pre-commit run --all-files` passes.
- CI on PR #8 at `e10c889e3aee`: `repo-hygiene` pass, `qa` pass; `guardrails` fails on G5 only (evidence block missing) for both evaluations: applicable `b289a95` (the A2 gate on `main`) and candidate. This is the first PR under ruleset `main` (id 30329592); the owner confirmed that the merge box marks `guardrails` Required and blocks the merge (T15).
- The race cannot be reproduced on demand; the fix removes its cause (no background maintenance is started).

No test calls the real model API or needs a model provider key.

## 5. Departures from the plan

None.

## 6. The diff

````diff
diff --git a/scripts/tests/test_gate.py b/scripts/tests/test_gate.py
index 1b66ea2..d099387 100644
--- a/scripts/tests/test_gate.py
+++ b/scripts/tests/test_gate.py
@@ -66,6 +66,13 @@ GIT_ENV = {
     "GIT_AUTHOR_EMAIL": "test@example.invalid",
     "GIT_COMMITTER_NAME": "test",
     "GIT_COMMITTER_EMAIL": "test@example.invalid",
+    # No background maintenance in throw-away repositories: `git commit` may start
+    # `git maintenance run --auto`, whose lock file races the test's cleanup.
+    "GIT_CONFIG_COUNT": "2",
+    "GIT_CONFIG_KEY_0": "maintenance.auto",
+    "GIT_CONFIG_VALUE_0": "false",
+    "GIT_CONFIG_KEY_1": "gc.auto",
+    "GIT_CONFIG_VALUE_1": "0",
 }


diff --git a/scripts/tests/test_rules.py b/scripts/tests/test_rules.py
index 76e4338..4ec7ade 100644
--- a/scripts/tests/test_rules.py
+++ b/scripts/tests/test_rules.py
@@ -430,6 +430,13 @@ class GitRepoIntegrationTest(unittest.TestCase):
             "GIT_AUTHOR_EMAIL": "test@example.invalid",
             "GIT_COMMITTER_NAME": "test",
             "GIT_COMMITTER_EMAIL": "test@example.invalid",
+        # No background maintenance in throw-away repositories: `git commit` may start
+        # `git maintenance run --auto`, whose lock file races the test's cleanup.
+        "GIT_CONFIG_COUNT": "2",
+        "GIT_CONFIG_KEY_0": "maintenance.auto",
+        "GIT_CONFIG_VALUE_0": "false",
+        "GIT_CONFIG_KEY_1": "gc.auto",
+        "GIT_CONFIG_VALUE_1": "0",
         }
         return subprocess.run(
             ["git", *args], cwd=self.dir, env=env, capture_output=True, text=True, check=True
diff --git a/scripts/tests/test_selfjudge.py b/scripts/tests/test_selfjudge.py
index d79aec5..3fed07e 100644
--- a/scripts/tests/test_selfjudge.py
+++ b/scripts/tests/test_selfjudge.py
@@ -29,6 +29,13 @@ GIT_ENV = {
     "GIT_AUTHOR_EMAIL": "test@example.invalid",
     "GIT_COMMITTER_NAME": "test",
     "GIT_COMMITTER_EMAIL": "test@example.invalid",
+    # No background maintenance in throw-away repositories: `git commit` may start
+    # `git maintenance run --auto`, whose lock file races the test's cleanup.
+    "GIT_CONFIG_COUNT": "2",
+    "GIT_CONFIG_KEY_0": "maintenance.auto",
+    "GIT_CONFIG_VALUE_0": "false",
+    "GIT_CONFIG_KEY_1": "gc.auto",
+    "GIT_CONFIG_VALUE_1": "0",
 }


````

## 7. Question for the committee

1. Does the change remove the cause of the race without weakening any test (no assertion, fixture or tested behaviour changed)?
2. Is setting the configuration through `GIT_CONFIG_COUNT` limited to the tests' own temporary repositories, with no effect on the gate or on the real repository?

---

## Verdict

**Verdict**: `PASSED` · **Date**: 2026-12-23 · **Committee session**: `e5826d5a` (owner's manual review, not recorded in the governance tooling) · **Meeting**: not recorded

**Blockers**: none. The patch addresses the identified git maintenance race without weakening any test assertion or changing production behaviour. The git configuration is scoped to the test subprocess environments (command scope); no persistent repository or global configuration is modified. No plan departure or additional ADR is required. Minor, optional: the indentation of the seven added lines in `test_rules.py` differs from the other entries of the dictionary.

**Owner decision**: pending.

**Waiver**:
