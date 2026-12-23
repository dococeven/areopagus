# PR review — `CVN-N017-EA-S02` — PR #7 — guardrail gate, obs-check probe and governance wiring

**Story**: `CVN-N017-EA-S02` · **PR**: #7 · **Plan**: `documentation/reviews/2026-12-23-CVN-N017-EA-S02-github-governance-plan.md` · **Date**: 2026-12-23
**Reviewed base**: `40194c95b1d33185006706ad63598267adb45293` · **Reviewed code head**: `1312a5bb6ef32a0ed9d28506680e06ecb6a97ece` · **Revision**: 2; this dossier is added by the next commit, which is the reviewed head of the evidence block (the PR head commit, not the synthetic merge commit)

> **History.** Revision 1 (code head `34b8bf6`, dossier digest `e703dfaf…`): `REJECTED`, session `9c42415c` (owner's manual review), blockers B1 (incomplete evaluator output could yield `PASS`) and B2 (regression of the `main` push deny rules), non-blocking M1–M5. Revision 2: corrections in commit `1312a5b` (§1, last items; §5).
>
> Self-contained and public (A0012 invariant 4). The text above `## Verdict` is digested into the `committee_review` evidence block (`dossier_sha256`): after the review, only the verdict block may change. Any other change, a new commit, a merge from the base branch or a rebase invalidates the evidence and needs a new review.

## 1. What changed

- **Guardrail gate** (`scripts/guardrails_gate.py`, new; `.github/workflows/pr-workflow-guardrails.yml`). The job `guardrails` extracts `.github/guardrails/` and `scripts/` with `git archive` from the PR's base commit (applicable) and from its head commit (candidate), and runs each evaluator as a subprocess with A1's interface only (`--policy`, `--repo`, `PR_TITLE`, `PR_BODY`, `PR_LABELS`, `BASE_SHA`, `HEAD_SHA`), with a 120 s timeout. Outcome per side: `PASS` (exit 0, result lines, none failing), `FAIL` (exit 1 with a failing line), `ERROR` (anything else). The gate passes only if both are `PASS`. It refuses short SHAs and a head or base equal to `GITHUB_SHA` (the synthetic merge commit). It writes the step summary itself, best effort; the evaluators never receive `GITHUB_STEP_SUMMARY`. `scripts/guardrails.py` is unchanged.
- **CI** (`.github/workflows/ci.yml`): `repo-hygiene` checks out with `fetch-depth: 0`, so that T01 finds the A1 commit.
- **obs-check probe** (`scripts/gov_probe.py`, new; `scripts/gov.sh`). `gov.sh obs-check` runs `gov_probe.py`, which generates a UUID, runs `GOV_OBS_CHECK [ARGS] --probe-id <uuid>` under an outer timeout (75 s, `GOV_OBS_TIMEOUT`) and accepts success only with exit 0 and the exact line `event=governance_probe result=found probe_id=<that uuid>`; otherwise exit 2 with `event=gov_refused capability=obs-check reason=…`.
- **Example environment file**: `.env.example` renamed `env.example` (same fake values); `.gitignore` negation removed; `private_file_patterns` now treats every `.env.*` as private.
- **Claude Code deny rules** (`.claude/settings.json`, edited by the owner): `git push` patterns narrowed to pushes that target `main`; `Read(./.env)` and `Read(./.env.*)` kept.
- **PR template**: owner checklist for control files (residual R10).
- **Corrections of the revision 1 review** (commit `1312a5b`):
  - **B1**: `classify()` returns `PASS` only with exit 0 and exactly one well-formed `guardrail=<rule> result=pass` line for each of G1–G6. A missing rule (`incomplete_results`), an unknown rule (`unknown_rule`), a duplicate (`duplicate_rule`), a malformed `guardrail=` line (`malformed_result`) or a `fail` line with exit 0 (`inconsistent_output`) is `ERROR`. The set G1–G6 is part of A1's interface (two-PR rule).
  - **B2**: deny rules (owner's edit) `Bash(git push * main)`, `Bash(git push * main *)`, `Bash(git push *:main)`, `Bash(git push *:main *)`, `Bash(git push *+main)`, `Bash(git push *+main *)`, `Bash(git push *refs/heads/main)`, `Bash(git push *refs/heads/main *)`: `main` as a target for any remote name and refspec position. Claude Code applies a deny rule to each subcommand of a compound command (<https://code.claude.com/docs/en/permissions>, "Compound commands", checked 2026-12-23), so a branch push followed by `gh pr create --base main` stays allowed; T13 models that splitting.
  - **M1**: `combine()` requires exactly the two sides `applicable` and `candidate`, each once. **M2**: `git archive` runs under the same timeout (`extraction_timeout`). **M3**: `gov_probe.py` forwards only `event=` lines of the tooling's output. **M4**: result details are escaped in the step summary (`|`, newlines, `<`).
- **Documents** (not reproduced in §6; their content follows the plan): `GITHUB_SETUP.md` rewritten as target configuration (ruleset in strict mode, checks pinned to GitHub Actions, empty bypass list, temporary break-glass, pre-change capture table, sanitised evidence, rollback that disables the ruleset); `STORY_WORKFLOW.md` states and entry conditions aligned on the tracker, committee verdicts mapped to transitions, `Test failed` limited to unexpected failures; `SECURITY.md` R10 result and two new residual risks; `GOVERNANCE_TOOLING.md` probe contract; `COMMITTEE_CONTEXT.md` version 7; A0009 invariant 1 wording (`env.example`) with the ADR index note; `CLAUDE.md` step 14 and `story-advance` state names; plan dossier revision 2 with its verdict block and §13.

## 2. Sensitive paths touched

| Path | Control |
|---|---|
| `.github/workflows/pr-workflow-guardrails.yml`, `.github/workflows/ci.yml` | G3 (code path; plan `PASSED`), G5 (this review), owner checklist (R10) |
| `.github/guardrails/policy.toml` | G5; judged by the applicable policy from `main`; T07 |
| `.github/PULL_REQUEST_TEMPLATE.md` | G5 |
| `scripts/guardrails_gate.py`, `scripts/gov_probe.py`, `scripts/gov.sh`, `scripts/tests/*` | G5; `script_tests` in `repo-hygiene`; owner checklist |
| `.claude/settings.json` | G5; T12–T13 |
| `.gitignore` | G5; T14; `private_files` |
| `CLAUDE.md`, `documentation/process/COMMITTEE_CONTEXT.md` | G5; G4 (ADR change) |
| `documentation/adr/A0009-public-repository-hygiene.md` | G3, G4 (index and context updated) |

## 3. Conformance to the plan

| Plan item | Where in the diff | Status |
|---|---|---|
| Gate with A1's interface, both evaluations required (§3.3.2, B1) | `scripts/guardrails_gate.py`, workflow | done |
| Each side from its own commit; merge commit never used (§13 C1) | `guardrails_gate.py` (`git archive`, `merge_commit_used`) | done |
| Summary failure does not change the result (§13 C9) | `guardrails_gate.main` | done |
| Probe contract with caller-generated id and outer timeout (§3.3.5, §13 C3) | `scripts/gov_probe.py`, `scripts/gov.sh`, `GOVERNANCE_TOOLING.md` | done; the probe argument is appended after the configured command (`GOV_OBS_CHECK [ARGS] --probe-id <uuid>`), see §5 |
| Owner checklist (§3.3.3) | PR template, `GITHUB_SETUP.md` | done |
| Target settings, strict mode, empty bypass, break-glass (§3.3.1) | `GITHUB_SETUP.md` | done (applied after merge) |
| Pre-change capture, sanitised evidence, rollback (§13 C2, C6) | `GITHUB_SETUP.md` | done |
| States and transitions (§3.3.6, §13 C5) | `STORY_WORKFLOW.md`, `story-advance`, `CLAUDE.md` | done |
| `env.example`, `.env.*` private (§3.3.6) | rename, `.gitignore`, `policy.toml`, A0009 | done |
| `git push` deny patterns (§3.3.6) | `.claude/settings.json` | done |
| Tests T01–T14, T17–T22 (§7, §13) | `scripts/tests/` | done; T15–T16 after merge |

## 4. Tests and evidence

- Local: `python3 -m unittest discover -s scripts/tests -t .` — 114 tests, all pass (A1 baseline 73); `pre-commit run --all-files` passes; every `scripts/hygiene.py` check passes.
- CI on PR #7 (revision 1) at `34b8bf6c773c86d71f4c3d2438aa3cee285916e2`: `repo-hygiene` pass (including T01 against the A1 commit), `qa` pass (skipped visibly, no `pyproject.toml`), `guardrails` fail as expected: applicable (`40194c95b1d33185006706ad63598267adb45293`) and candidate both report G1, G2, G4, G6 pass and G3, G5 fail for the missing evidence block. This run is itself the first real applicable-and-candidate evaluation.
- Live check of the deny rules in Claude Code (2026-12-23, harmless commands: `--dry-run` to a non-existent remote): `git push --dry-run <remote> main` and `git push --dry-run <remote> feature main` denied by the permission rules; `git push --dry-run <remote> chore/x && echo "--base main"` allowed (git ran and failed on the missing remote).
- B1 regression tests: `only_g1`, `missing_g5`, `unknown`, `duplicate`, `malformed`, `fail_exit0` on either side are `ERROR` and fail the gate; `classify()` unit cases. B2: T13 covers `upstream main`, `origin feature main`, `origin main --force`, `+main`, `+x:main`, `HEAD:refs/heads/main`, `-u upstream feature:main`, a compound command ending in a push to `main`; allowed: `chore/main-fix`, `main-fix`, branch push then `gh pr create --base main` (with `&&` or `;`). M1–M4 tests.
- Negative controls: T03–T05 (fail and error on either side, missing policy or evaluator, timeout, crash), T07–T08 (weakened candidate policies refused by the applicable one), T11/T19–T20 (other id, malformed id, silent success, non-zero exit, hung command refused), T13 (branch push followed by `--base main` allowed, pushes to `main` denied), T18 (evidence invalid after rebase or merge from a moved base).
- Positive controls: T02, T09 (documentation change passes both), T01 passing case, T18 control (valid evidence before the base moves).
- Carried obligations: identity model and event types (target configuration); guardrails judge themselves (gate, T06–T09); break-glass in force after the settings; differential case recorded (T06, T08); R10 verified and recorded (`GITHUB_SETUP.md`, `SECURITY.md`); `make obs-check` passing is T16, after the owner wires `.governance.mk`.

No test calls the real model API or needs a model provider key.

## 5. Departures from the plan

- **Probe argument position.** Plan §13 C3 wrote `GOV_OBS_CHECK --probe-id <uuid>`. The configured command is a program with fixed arguments (for example an interpreter and a script), so inserting the option after the program breaks it; the option is appended after the command: `GOV_OBS_CHECK [ARGS] --probe-id <uuid>`. Recorded in the plan's §13 and in `GOVERNANCE_TOOLING.md`. The contract (caller-generated id, exact echo, outer timeout) is unchanged.
- **New file `scripts/gov_probe.py`.** The plan put the check in `gov.sh`; a POSIX shell has no portable timeout on the owner's platform, so the check is a standard-library Python script called by `gov.sh`. Added to the owner checklist's list of control files.
- **The ADR index statuses stay `draft`.** The index says ADRs become `active` once A1 merges; changing the status of all seventeen ADR files is outside A2's plan and is left to the owner.

- **Known limit of the deny rules** (documented, residual R9): they match command text only, so `git -C . push origin main`, `git -c … push origin main` and a bare `git push` on a local `main` are not caught; the ruleset is the control once applied.
- **M5** (CI on the final head): to be checked by the owner before merge.

## 6. The diff

Code, workflows, settings and tests (`git diff 40194c95b1d3...1312a5bb6ef3 -- scripts .github .claude .gitignore env.example .env.example`):

````diff
diff --git a/.claude/settings.json b/.claude/settings.json
index c77b27b..b8bce44 100644
--- a/.claude/settings.json
+++ b/.claude/settings.json
@@ -15,9 +15,14 @@
       "Bash(* local)",
       "Bash(*=local/*)",
       "Bash(gh pr merge*)",
-      "Bash(git push * main*)",
-      "Bash(git push * HEAD:main*)",
-      "Bash(git push *:main*)",
+      "Bash(git push * main)",
+      "Bash(git push * main *)",
+      "Bash(git push *:main)",
+      "Bash(git push *:main *)",
+      "Bash(git push *+main)",
+      "Bash(git push *+main *)",
+      "Bash(git push *refs/heads/main)",
+      "Bash(git push *refs/heads/main *)",
       "Bash(gh api *rulesets*)",
       "Bash(gh api *branches/*/protection*)",
       "Bash(gh ruleset *)"
diff --git a/.claude/skills/story-advance/SKILL.md b/.claude/skills/story-advance/SKILL.md
index d855edf..c1c9c55 100644
--- a/.claude/skills/story-advance/SKILL.md
+++ b/.claude/skills/story-advance/SKILL.md
@@ -6,20 +6,23 @@ disable-model-invocation: true

 # story-advance

-Follows `documentation/process/SKILL_AUTHORING_STANDARD.md`. States and criteria: `documentation/process/STORY_WORKFLOW.md` (`New`, `Planned`, `Plan in review`, `Ready`, `In progress`, `In review`, `Done`, `Closed`).
+Follows `documentation/process/SKILL_AUTHORING_STANDARD.md`. States and criteria: `documentation/process/STORY_WORKFLOW.md` (main path `New`, `In specification`, `Specified`, `In progress`, `Developed`, `In testing`, `Tested`, `Closed`; exception states `On hold`, `Test failed`, `Rejected`, set only on the owner's instruction).

 ## Steps

 1. Run `make obs-check`. If it fails, stop and report.
 2. Read the Story's current state through the governance tooling. The target must be a transition allowed by `STORY_WORKFLOW.md`; otherwise stop.
 3. Check the target's entry criteria and gather the evidence:
-   - `Ready`: the plan's verdict block shows `PASSED`, or `REJECTED`/`INCONCLUSIVE` with a complete owner waiver; the session is logged as a meeting.
-   - `In progress`: no other Story is `In progress`.
-   - `In review`: the PR exists with its title, `Story:` line and issue link.
-   - `Done`: the PR is merged by the owner (`gh pr view --json state,mergedAt`).
-   - `Closed`: every session of the Story is logged as a meeting; carried obligations are in the later Stories; the issue is closed.
+   - `In specification`: the branch exists and `make obs-check` passed.
+   - `Specified`: the plan's verdict block shows `PASSED`, or `REJECTED`/`INCONCLUSIVE` with a complete owner waiver; the session is logged as a meeting.
+   - `In progress`: no other Story is in `In progress`, `Developed`, `In testing` or `Tested`.
+   - `Developed`: the PR exists with its title, `Story:` line and issue link; local checks green.
+   - `In testing`: the reviews have started (committee `pr_review` when a sensitive path changed, CodeRabbit rounds).
+   - `Tested`: the review is accepted, the evidence block matches the head, the required checks are green.
+   - `Closed`: the PR is merged by the owner (`gh pr view --json state,mergedAt`); every post-merge action and acceptance criterion of the plan is done; every session of the Story is logged as a meeting; carried obligations are in the later Stories; the issue is closed.
+   - `Test failed` only for an unexpected failure: a red G5 before the `pr_review` or a planned negative test is not one.
 4. If a criterion fails, stop and say which.
-5. Change the state with `make story-state ARGS="..."` (commands from `.governance.mk`), with the verdict or evidence as identifiers (session id, `meeting#<n>`, PR number). Before A2, ask the owner to change it.
+5. Change the state with `make story-state ARGS="..."` (commands from `.governance.mk`), with the verdict or evidence as identifiers (session id, `meeting#<n>`, PR number). If the tooling is not wired (`event=gov_refused`), ask the owner to change it.
 6. Update the `State` line of `documentation/stories/<STORY-ID>.md` on the Story's branch while it is open, and report the new state.

 Never merge, push to `main` or write a waiver to make a criterion pass.
diff --git a/.github/PULL_REQUEST_TEMPLATE.md b/.github/PULL_REQUEST_TEMPLATE.md
index b29ff6e..7447b03 100644
--- a/.github/PULL_REQUEST_TEMPLATE.md
+++ b/.github/PULL_REQUEST_TEMPLATE.md
@@ -18,6 +18,18 @@ Plan: documentation/reviews/<plan dossier>.md
 - [ ] No host, key, cluster, namespace or private string (forbidden-strings check run).
 - [ ] ADR changes update `documentation/adr/index.md` and `documentation/process/COMMITTEE_CONTEXT.md` (G4).

+## Owner checklist for control files
+
+<!-- Required when the PR changes .github/workflows/, .github/actions/, .github/guardrails/,
+scripts/guardrails.py, scripts/guardrails_gate.py, scripts/hygiene.py, scripts/check_pins.py,
+scripts/gov.sh or scripts/gov_probe.py (residual R10, documentation/process/GITHUB_SETUP.md).
+Ticked by the owner before merging. Otherwise delete this section. -->
+
+- [ ] The `guardrails` log shows `evaluation=applicable sha=<base SHA> outcome=PASS` and `evaluation=candidate sha=<head SHA> outcome=PASS`.
+- [ ] The workflow diff neither removes nor weakens the gate step, its conditions or its trigger types.
+- [ ] The three required checks are still reported by GitHub Actions under their names.
+- [ ] The committee `pr_review` evidence block matches the current head.
+
 ## Dependencies

 <!-- Required when pyproject.toml or uv.lock changes (G6): why, and the changelog of every LangChain or LangGraph package moved. Otherwise delete this section. -->
diff --git a/.github/guardrails/policy.toml b/.github/guardrails/policy.toml
index 568c9d8..281a9bc 100644
--- a/.github/guardrails/policy.toml
+++ b/.github/guardrails/policy.toml
@@ -172,7 +172,7 @@ private_file_patterns = [
   '(^|/)local/',
   '(^|/)clients[^/]*\.ya?ml$',
   '(^|/)\.env$',
-  '(^|/)\.env\.(?!example$)[^/]+$',
+  '(^|/)\.env\.[^/]+$',  # every .env.* is private; the example file is env.example (A2)
   '\.(sqlite|sqlite3|db)(-wal|-shm|-journal)?$',
 ]
 # Workflow content that would give the repository a publishing path
diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml
index 163c923..0979b78 100644
--- a/.github/workflows/ci.yml
+++ b/.github/workflows/ci.yml
@@ -21,6 +21,8 @@ jobs:
     steps:
       - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
         with:
+          # Full history: the gate tests (T01) run A1's evaluator from its commit.
+          fetch-depth: 0
           persist-credentials: false
       - name: Install uv and detect-secrets (hash-verified)
         run: |
diff --git a/.github/workflows/pr-workflow-guardrails.yml b/.github/workflows/pr-workflow-guardrails.yml
index a80ecc3..51bbe01 100644
--- a/.github/workflows/pr-workflow-guardrails.yml
+++ b/.github/workflows/pr-workflow-guardrails.yml
@@ -1,7 +1,10 @@
-# PR guardrails G1-G6 (plan §3.3). Runs scripts/guardrails.py with the policy in
-# .github/guardrails/policy.toml. Never pull_request_target: the PR's code runs
-# with read-only permissions and no secrets.
-# From Story A2 it also evaluates the applicable policy from the base branch.
+# PR guardrails G1-G6. scripts/guardrails_gate.py runs the evaluator and policy of
+# the PR's base commit (applicable) and of its head commit (candidate), each
+# extracted from its own commit, and passes only if both pass (A2 plan §3.3.2).
+# BASE_SHA and HEAD_SHA are the PR's base and head; the synthetic merge commit
+# (GITHUB_SHA) is never used as either. Never pull_request_target: the PR's code
+# runs with read-only permissions and no secrets.
+# Owner checklist for changes to this file: .github/PULL_REQUEST_TEMPLATE.md.
 name: pr-workflow-guardrails

 on:
@@ -25,11 +28,12 @@ jobs:
         with:
           fetch-depth: 0
           persist-credentials: false
-      - name: Evaluate G1-G6
+      - name: Evaluate G1-G6 (applicable and candidate)
         env:
           PR_TITLE: ${{ github.event.pull_request.title }}
           PR_BODY: ${{ github.event.pull_request.body }}
           PR_LABELS: ${{ toJSON(github.event.pull_request.labels.*.name) }}
           BASE_SHA: ${{ github.event.pull_request.base.sha }}
           HEAD_SHA: ${{ github.event.pull_request.head.sha }}
-        run: python3 scripts/guardrails.py
+          GUARDRAILS_TIMEOUT: "120"
+        run: python3 scripts/guardrails_gate.py --repo .
diff --git a/.gitignore b/.gitignore
index ec98eab..5585b64 100644
--- a/.gitignore
+++ b/.gitignore
@@ -2,7 +2,6 @@
 local/
 .env
 .env.*
-!.env.example
 .forbidden-strings
 .governance.mk
 clients*.yaml
diff --git a/.env.example b/env.example
similarity index 100%
rename from .env.example
rename to env.example
diff --git a/scripts/gov.sh b/scripts/gov.sh
index aaecca5..ccede29 100755
--- a/scripts/gov.sh
+++ b/scripts/gov.sh
@@ -38,5 +38,11 @@ AREOPAGUS_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
 cd "$GOV_DIR"
 # The command comes from the owner's private .governance.mk; it is split on
 # spaces on purpose (a program and its fixed arguments).
+if [ "$capability" = obs-check ]; then
+  # The probe id is generated here, not by the tooling, and the answer must
+  # echo it within an outer timeout (A2 plan §3.3.5, §13 C3).
+  # shellcheck disable=SC2086
+  exec python3 "$AREOPAGUS_ROOT/scripts/gov_probe.py" -- $command "$@"
+fi
 # shellcheck disable=SC2086
 exec $command "$@"
diff --git a/scripts/gov_probe.py b/scripts/gov_probe.py
new file mode 100644
index 0000000..be2e124
--- /dev/null
+++ b/scripts/gov_probe.py
@@ -0,0 +1,74 @@
+#!/usr/bin/env python3
+"""Runs the governance observability probe and checks its answer (A2 plan §3.3.5, §13 C3).
+
+Usage: gov_probe.py [--timeout SECONDS] -- COMMAND [ARGS...]
+
+The caller, not the tooling, generates the ``probe_id``. The command is run as
+``COMMAND [ARGS...] --probe-id <uuid>`` under an outer timeout (default 75 s,
+``GOV_OBS_TIMEOUT``), longer than the probe's own 60 s. Success requires exit 0
+**and** the exact line ``event=governance_probe result=found probe_id=<the same uuid>``.
+Anything else is refused with exit 2 and ``event=gov_refused capability=obs-check``.
+Only ``event=`` lines of the command's output are passed on. Standard library only.
+"""
+
+from __future__ import annotations
+
+import argparse
+import os
+import re
+import subprocess
+import sys
+import uuid
+
+DEFAULT_TIMEOUT = float(os.environ.get("GOV_OBS_TIMEOUT", "75"))
+EVENT_LINE = re.compile(r"^event=[a-z_]+( [a-z_]+=[A-Za-z0-9_.:-]+)*$")
+
+
+def refuse(reason: str, probe_id: str) -> int:
+    print(f"event=gov_refused capability=obs-check reason={reason} probe_id={probe_id}", file=sys.stderr)
+    return 2
+
+
+def probe(command: list[str], timeout: float, probe_id: str | None = None) -> int:
+    probe_id = probe_id or str(uuid.uuid4())
+    if not command:
+        return refuse("capability_not_configured", probe_id)
+    try:
+        proc = subprocess.run(
+            [*command, "--probe-id", probe_id],
+            capture_output=True,
+            text=True,
+            timeout=timeout,
+        )
+    except subprocess.TimeoutExpired:
+        return refuse("timeout", probe_id)
+    except OSError:
+        return refuse("command_not_runnable", probe_id)
+    # Only structured event lines are passed on; any other output of the private
+    # tooling (addresses, queries, payloads) stays out of the caller's terminal.
+    for line in proc.stdout.splitlines():
+        if EVENT_LINE.match(line):
+            print(line)
+    for line in proc.stderr.splitlines():
+        if EVENT_LINE.match(line):
+            print(line, file=sys.stderr)
+    if proc.returncode != 0:
+        return refuse(f"probe_failed_exit_{proc.returncode}", probe_id)
+    expected = f"event=governance_probe result=found probe_id={probe_id}"
+    if expected not in (line.strip() for line in proc.stdout.splitlines()):
+        return refuse("probe_not_confirmed", probe_id)
+    print(f"event=obs_check result=pass probe_id={probe_id}")
+    return 0
+
+
+def main(argv: list[str] | None = None) -> int:
+    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
+    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
+    parser.add_argument("command", nargs=argparse.REMAINDER)
+    args = parser.parse_args(argv)
+    command = args.command[1:] if args.command[:1] == ["--"] else args.command
+    return probe(command, args.timeout)
+
+
+if __name__ == "__main__":
+    sys.exit(main())
diff --git a/scripts/guardrails_gate.py b/scripts/guardrails_gate.py
new file mode 100644
index 0000000..23b8d7c
--- /dev/null
+++ b/scripts/guardrails_gate.py
@@ -0,0 +1,221 @@
+#!/usr/bin/env python3
+"""Guardrail gate: judges a pull request with the applicable and the candidate policy.
+
+Story A2 (plan §3.3.2 and §13 C1, C9). Standard library only.
+
+- **Applicable**: the evaluator and policy of the PR's base commit (``BASE_SHA``).
+- **Candidate**: the evaluator and policy of the PR's head commit (``HEAD_SHA``).
+
+Both are extracted with ``git archive`` from their own commit, never taken from the
+checked-out tree, which on a ``pull_request`` event is the synthetic merge commit
+(``GITHUB_SHA``). Each evaluator is called only with the interface frozen at A1
+(``40194c95b1d33185006706ad63598267adb45293``): ``--policy``, ``--repo`` and the
+environment variables ``PR_TITLE``, ``PR_BODY``, ``PR_LABELS``, ``BASE_SHA``,
+``HEAD_SHA``. Changing that interface takes two PRs (plan §3.3.2).
+
+Outcome of one evaluation:
+
+- ``PASS``: exit 0 and a complete result set: exactly one well-formed
+  ``guardrail=<rule> result=pass`` line for each of G1-G6, no other ``guardrail=``
+  line (no unknown, duplicate or malformed rule);
+- ``FAIL``: exit 1 and at least one well-formed ``result=fail`` line;
+- ``ERROR``: anything else (an incomplete or invalid result set with exit 0, exit 2
+  or another code, a crash, a timeout, a missing evaluator or policy, a failed or
+  timed-out extraction).
+
+The set G1-G6 is part of A1's interface: changing it takes two PRs. The gate passes
+if and only if exactly two evaluations, applicable and candidate, are ``PASS``. It exits 0 on pass, 1
+otherwise. The step summary is written by the gate, best effort: a failure to write
+it never changes the exit code.
+"""
+
+from __future__ import annotations
+
+import argparse
+import dataclasses
+import io
+import os
+import re
+import subprocess
+import sys
+import tarfile
+import tempfile
+from pathlib import Path
+
+EVALUATOR = "scripts/guardrails.py"
+POLICY = ".github/guardrails/policy.toml"
+EXTRACTED = (".github/guardrails", "scripts")
+INPUTS = ("PR_TITLE", "PR_BODY", "PR_LABELS", "BASE_SHA", "HEAD_SHA")
+DEFAULT_TIMEOUT = float(os.environ.get("GUARDRAILS_TIMEOUT", "120"))
+EXPECTED_RULES = ("G1", "G2", "G3", "G4", "G5", "G6")
+SIDES = ("applicable", "candidate")
+SHA = re.compile(r"^[0-9a-f]{40}$")
+RESULT_LINE = re.compile(r"^guardrail=(?P<rule>\S+) result=(?P<result>pass|fail) detail=(?P<detail>.*)$")
+
+
+@dataclasses.dataclass
+class Evaluation:
+    side: str
+    sha: str
+    outcome: str
+    exit_code: int | None
+    reason: str = ""
+    stdout: str = ""
+
+    def results(self) -> list[tuple[str, str, str]]:
+        found = []
+        for line in self.stdout.splitlines():
+            match = RESULT_LINE.match(line)
+            if match:
+                found.append((match["rule"], match["result"], match["detail"]))
+        return found
+
+
+def result_set(stdout: str) -> tuple[list[tuple[str, str]], bool]:
+    """The (rule, result) pairs of the output, and whether every ``guardrail=`` line is well formed."""
+    pairs, well_formed = [], True
+    for line in stdout.splitlines():
+        if not line.startswith("guardrail="):
+            continue
+        match = RESULT_LINE.match(line)
+        if match is None:
+            well_formed = False
+        else:
+            pairs.append((match["rule"], match["result"]))
+    return pairs, well_formed
+
+
+def classify(exit_code: int, stdout: str) -> tuple[str, str]:
+    pairs, well_formed = result_set(stdout)
+    rules = [rule for rule, _ in pairs]
+    if exit_code == 1 and any(result == "fail" for _, result in pairs):
+        return "FAIL", ""
+    if exit_code != 0:
+        return "ERROR", f"exit_{exit_code}"
+    if not well_formed:
+        return "ERROR", "malformed_result"
+    if sorted(rules) != sorted(set(rules)):
+        return "ERROR", "duplicate_rule"
+    if set(rules) - set(EXPECTED_RULES):
+        return "ERROR", "unknown_rule"
+    if set(rules) != set(EXPECTED_RULES):
+        return "ERROR", "incomplete_results"
+    if any(result != "pass" for _, result in pairs):
+        return "ERROR", "inconsistent_output"
+    return "PASS", ""
+
+
+def combine(evaluations: list[tuple[str, str]]) -> bool:
+    """Pass if and only if there are exactly the two sides, each once, both ``PASS``."""
+    sides = [side for side, _ in evaluations]
+    return sorted(sides) == sorted(SIDES) and all(outcome == "PASS" for _, outcome in evaluations)
+
+
+def extract(repo: Path, sha: str, target: Path, timeout: float = DEFAULT_TIMEOUT) -> None:
+    """Extract the evaluator and policy directories of one commit into ``target``."""
+    archive = subprocess.run(
+        ["git", "-C", str(repo), "archive", "--format=tar", sha, *EXTRACTED],
+        capture_output=True,
+        check=True,
+        timeout=timeout,
+    ).stdout
+    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
+        tar.extractall(target, filter="data")
+
+
+def run_evaluation(side: str, sha: str, repo: Path, env: dict[str, str], workdir: Path, timeout: float) -> Evaluation:
+    target = workdir / side
+    target.mkdir(parents=True)
+    try:
+        extract(repo, sha, target, timeout)
+    except subprocess.TimeoutExpired:
+        return Evaluation(side, sha, "ERROR", None, "extraction_timeout")
+    except (subprocess.CalledProcessError, tarfile.TarError, OSError):
+        return Evaluation(side, sha, "ERROR", None, f"no_{side}_policy")
+    evaluator, policy = target / EVALUATOR, target / POLICY
+    if not policy.is_file():
+        return Evaluation(side, sha, "ERROR", None, f"no_{side}_policy")
+    if not evaluator.is_file():
+        return Evaluation(side, sha, "ERROR", None, f"no_{side}_evaluator")
+    child_env = {k: v for k, v in env.items() if k != "GITHUB_STEP_SUMMARY"}
+    try:
+        proc = subprocess.run(
+            [sys.executable, str(evaluator), "--policy", str(policy), "--repo", str(repo)],
+            env=child_env,
+            capture_output=True,
+            text=True,
+            timeout=timeout,
+        )
+    except subprocess.TimeoutExpired as exc:
+        out = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
+        return Evaluation(side, sha, "ERROR", None, "timeout", out)
+    outcome, reason = classify(proc.returncode, proc.stdout)
+    return Evaluation(side, sha, outcome, proc.returncode, reason, proc.stdout)
+
+
+def _cell(text: str) -> str:
+    """Text safe inside one Markdown table cell."""
+    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\r", " ").replace("\n", " ").replace("<", "&lt;")
+
+
+def write_summary(path: str, evaluations: list[Evaluation], passed: bool) -> None:
+    lines = [f"## Guardrail gate: {'PASS' if passed else '**FAIL**'}\n"]
+    for ev in evaluations:
+        lines.append(f"\n### {ev.side} (`{ev.sha[:12]}`): {ev.outcome} {ev.reason}\n\n")
+        lines.append("| Rule | Result | Detail |\n|---|---|---|\n")
+        for rule, result, detail in ev.results():
+            lines.append(f"| {_cell(rule)} | {'pass' if result == 'pass' else '**fail**'} | {_cell(detail.strip(chr(34)))} |\n")
+    with open(path, "a", encoding="utf-8") as handle:
+        handle.writelines(lines)
+
+
+def gate(repo: Path, env: dict[str, str], timeout: float = DEFAULT_TIMEOUT) -> tuple[bool, list[Evaluation]]:
+    missing = [name for name in INPUTS if name not in env and name not in ("PR_BODY", "PR_LABELS")]
+    base, head = env.get("BASE_SHA", ""), env.get("HEAD_SHA", "")
+    problem = ""
+    if missing:
+        problem = "missing_input"
+    elif not (SHA.match(base) and SHA.match(head)):
+        problem = "sha_not_full"
+    elif env.get("GITHUB_SHA") and env["GITHUB_SHA"] in (base, head):
+        problem = "merge_commit_used"
+    if problem:
+        print(f"event=guardrails_refused reason={problem}")
+        return False, [Evaluation(side, sha, "ERROR", None, problem) for side, sha in (("applicable", base), ("candidate", head))]
+    with tempfile.TemporaryDirectory() as tmp:
+        evaluations = [
+            run_evaluation("applicable", base, repo, env, Path(tmp), timeout),
+            run_evaluation("candidate", head, repo, env, Path(tmp), timeout),
+        ]
+    for ev in evaluations:
+        print(f"::group::{ev.side} evaluation")
+        sys.stdout.write(ev.stdout)
+        print("::endgroup::")
+        if ev.reason.startswith("no_"):
+            print(f"event=guardrails_refused reason={ev.reason}")
+        exit_code = "none" if ev.exit_code is None else ev.exit_code
+        print(f"evaluation={ev.side} sha={ev.sha} outcome={ev.outcome} exit={exit_code} reason={ev.reason or 'none'}")
+    passed = combine([(ev.side, ev.outcome) for ev in evaluations])
+    print(f"gate=guardrails result={'PASS' if passed else 'FAIL'}")
+    if not passed:
+        print("::error title=guardrail gate::both the applicable and the candidate evaluation must pass")
+    return passed, evaluations
+
+
+def main(argv: list[str] | None = None) -> int:
+    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
+    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="git repository holding both commits")
+    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="seconds per evaluation")
+    args = parser.parse_args(argv)
+    passed, evaluations = gate(args.repo.resolve(), dict(os.environ), args.timeout)
+    summary = os.environ.get("GITHUB_STEP_SUMMARY")
+    if summary:
+        try:
+            write_summary(summary, evaluations, passed)
+        except OSError as exc:
+            print(f"event=guardrails_summary_failed detail={type(exc).__name__}")
+    return 0 if passed else 1
+
+
+if __name__ == "__main__":
+    sys.exit(main())
diff --git a/scripts/tests/test_gate.py b/scripts/tests/test_gate.py
new file mode 100644
index 0000000..1b66ea2
--- /dev/null
+++ b/scripts/tests/test_gate.py
@@ -0,0 +1,316 @@
+"""The guardrail gate (A2 plan §3.3.2, §7 T01-T05, §13 C1 T17, C9 T21).
+
+Stub evaluators are committed in temporary git repositories, so that each test goes
+through the gate's real extraction (``git archive``) and subprocess call. Each stub
+checks that it was called with A1's interface only.
+"""
+
+from __future__ import annotations
+
+import contextlib
+import io
+import os
+import shutil
+import subprocess
+import tempfile
+import unittest
+from pathlib import Path
+
+from scripts import guardrails_gate
+
+ROOT = Path(__file__).resolve().parents[2]
+A1_COMMIT = "40194c95b1d33185006706ad63598267adb45293"  # Story A1 merge commit, not a secret  # pragma: allowlist secret
+
+STUB = '''import os, sys, time
+args = sys.argv[1:]
+if len(args) != 4 or args[0] != "--policy" or args[2] != "--repo":
+    print("stub=bad_interface"); sys.exit(5)
+if not all(name in os.environ for name in ("PR_TITLE", "BASE_SHA", "HEAD_SHA")):
+    print("stub=missing_env"); sys.exit(6)
+print("stub={name}")
+behaviour = "{behaviour}"
+RULES = ["G1", "G2", "G3", "G4", "G5", "G6"]
+def emit(rules, failing=()):
+    for rule in rules:
+        print(f'guardrail={{rule}} result={{"fail" if rule in failing else "pass"}} detail="x"')
+if behaviour == "pass":
+    emit(RULES); sys.exit(0)
+if behaviour == "fail":
+    emit(RULES, failing=("G5",)); sys.exit(1)
+if behaviour == "only_g1":
+    emit(["G1"]); sys.exit(0)
+if behaviour == "missing_g5":
+    emit(["G1", "G2", "G3", "G4", "G6"]); sys.exit(0)
+if behaviour == "unknown":
+    emit(RULES + ["G7"]); sys.exit(0)
+if behaviour == "duplicate":
+    emit(RULES + ["G3"]); sys.exit(0)
+if behaviour == "malformed":
+    emit(RULES); print("guardrail=G6 result=maybe"); sys.exit(0)
+if behaviour == "fail_exit0":
+    emit(RULES, failing=("G2",)); sys.exit(0)
+if behaviour == "exit2":
+    print("event=guardrails_refused reason=missing_input"); sys.exit(2)
+if behaviour == "exit3":
+    sys.exit(3)
+if behaviour == "crash":
+    raise RuntimeError("boom")
+if behaviour == "sleep":
+    time.sleep(30)
+if behaviour == "silent0":
+    sys.exit(0)
+'''
+
+GIT_ENV = {
+    "GIT_AUTHOR_NAME": "test",
+    "GIT_AUTHOR_EMAIL": "test@example.invalid",
+    "GIT_COMMITTER_NAME": "test",
+    "GIT_COMMITTER_EMAIL": "test@example.invalid",
+}
+
+
+def quiet(fn, *args, **kwargs):
+    with contextlib.redirect_stdout(io.StringIO()) as out:
+        result = fn(*args, **kwargs)
+    return result, out.getvalue()
+
+
+@unittest.skipUnless(shutil.which("git"), "git not installed")
+class StubRepo(unittest.TestCase):
+    def setUp(self) -> None:
+        self.dir = Path(tempfile.mkdtemp())
+        self.git("init", "-q", "-b", "main")
+
+    def tearDown(self) -> None:
+        shutil.rmtree(self.dir)
+
+    def git(self, *args: str) -> str:
+        return subprocess.run(
+            ["git", *args], cwd=self.dir, env={**os.environ, **GIT_ENV}, capture_output=True, text=True, check=True
+        ).stdout.strip()
+
+    def commit_stub(self, name: str, behaviour: str, policy: bool = True, evaluator: bool = True) -> str:
+        for rel in ("scripts/guardrails.py", ".github/guardrails/policy.toml"):
+            (self.dir / rel).unlink(missing_ok=True)
+        (self.dir / "scripts").mkdir(exist_ok=True)
+        (self.dir / ".github/guardrails").mkdir(parents=True, exist_ok=True)
+        (self.dir / "scripts/README").write_text(name, encoding="utf-8")
+        if evaluator:
+            (self.dir / "scripts/guardrails.py").write_text(STUB.format(name=name, behaviour=behaviour), encoding="utf-8")
+        if policy:
+            (self.dir / ".github/guardrails/policy.toml").write_text(f"# {name}\n", encoding="utf-8")
+        self.git("add", "-A")
+        self.git("commit", "-q", "--allow-empty", "-m", name)
+        return self.git("rev-parse", "HEAD")
+
+    def run_gate(self, base: str, head: str, timeout: float = 20, **extra: str):
+        env = {**os.environ, "PR_TITLE": "t", "PR_BODY": "", "PR_LABELS": "[]", "BASE_SHA": base, "HEAD_SHA": head, **extra}
+        env.pop("GITHUB_SHA", None)
+        env.update(extra)
+        (passed, evaluations), out = quiet(guardrails_gate.gate, self.dir, env, timeout)
+        return passed, {ev.side: ev for ev in evaluations}, out
+
+    def pair(self, applicable: str, candidate: str, **kwargs):
+        base = self.commit_stub("applicable", applicable)
+        head = self.commit_stub("candidate", candidate)
+        return self.run_gate(base, head, **kwargs)
+
+
+class GateMatrixTest(StubRepo):
+    """T02-T04: only PASS x PASS passes; FAIL or ERROR on either side fails."""
+
+    def test_t02_pass_pass(self) -> None:
+        passed, ev, out = self.pair("pass", "pass")
+        self.assertTrue(passed, out)
+        self.assertEqual((ev["applicable"].outcome, ev["candidate"].outcome), ("PASS", "PASS"))
+        self.assertIn("gate=guardrails result=PASS", out)
+
+    def test_t03_any_fail(self) -> None:
+        for applicable, candidate in (("pass", "fail"), ("fail", "pass"), ("fail", "fail")):
+            with self.subTest(applicable=applicable, candidate=candidate):
+                passed, ev, out = self.pair(applicable, candidate)
+                self.assertFalse(passed)
+                self.assertIn("gate=guardrails result=FAIL", out)
+                self.assertIn("FAIL", (ev["applicable"].outcome, ev["candidate"].outcome))
+
+    def test_t04_any_error(self) -> None:
+        cases = [("exit2", "pass"), ("pass", "exit2"), ("exit3", "pass"), ("pass", "crash"),
+                 ("silent0", "pass"), ("pass", "silent0"), ("crash", "exit3")]
+        for applicable, candidate in cases:
+            with self.subTest(applicable=applicable, candidate=candidate):
+                passed, ev, out = self.pair(applicable, candidate)
+                self.assertFalse(passed)
+                self.assertIn("ERROR", (ev["applicable"].outcome, ev["candidate"].outcome), out)
+
+    def test_t04_crash_is_error_not_fail(self) -> None:
+        _, ev, _ = self.pair("pass", "crash")
+        self.assertEqual(ev["candidate"].outcome, "ERROR")
+
+    def test_t04_timeout(self) -> None:
+        passed, ev, out = self.pair("sleep", "pass", timeout=1)
+        self.assertFalse(passed)
+        self.assertEqual((ev["applicable"].outcome, ev["applicable"].reason), ("ERROR", "timeout"))
+
+    def test_t04_missing_evaluator(self) -> None:
+        base = self.commit_stub("applicable", "pass", evaluator=False)
+        head = self.commit_stub("candidate", "pass")
+        passed, ev, _ = self.run_gate(base, head)
+        self.assertFalse(passed)
+        self.assertEqual(ev["applicable"].reason, "no_applicable_evaluator")
+
+    def test_b1_incomplete_or_invalid_result_set_is_error(self) -> None:
+        cases = {"only_g1": "incomplete_results", "missing_g5": "incomplete_results", "unknown": "unknown_rule",
+                 "duplicate": "duplicate_rule", "malformed": "malformed_result", "fail_exit0": "inconsistent_output"}
+        for behaviour, reason in cases.items():
+            for side in ("applicable", "candidate"):
+                with self.subTest(behaviour=behaviour, side=side):
+                    pair = (behaviour, "pass") if side == "applicable" else ("pass", behaviour)
+                    passed, ev, out = self.pair(*pair)
+                    self.assertFalse(passed)
+                    self.assertEqual((ev[side].outcome, ev[side].reason), ("ERROR", reason), out)
+
+    def test_b1_classify(self) -> None:
+        full = "".join(f'guardrail=G{n} result=pass detail="x"\n' for n in range(1, 7))
+        self.assertEqual(guardrails_gate.classify(0, full), ("PASS", ""))
+        self.assertEqual(guardrails_gate.classify(0, 'guardrail=G1 result=pass detail="x"\n')[0], "ERROR")
+        self.assertEqual(guardrails_gate.classify(0, "")[0], "ERROR")
+        self.assertEqual(guardrails_gate.classify(1, full)[0], "ERROR")
+        self.assertEqual(guardrails_gate.classify(2, full)[0], "ERROR")
+
+    def test_m1_combine_requires_exactly_both_sides(self) -> None:
+        self.assertTrue(guardrails_gate.combine([("applicable", "PASS"), ("candidate", "PASS")]))
+        for evaluations in ([("applicable", "PASS")], [], [("candidate", "PASS"), ("candidate", "PASS")],
+                            [("applicable", "PASS"), ("candidate", "FAIL")],
+                            [("applicable", "PASS"), ("candidate", "PASS"), ("candidate", "PASS")],
+                            [("applicable", "ERROR"), ("candidate", "PASS")]):
+            with self.subTest(evaluations=evaluations):
+                self.assertFalse(guardrails_gate.combine(evaluations))
+
+    def test_m2_extraction_timeout(self) -> None:
+        head = self.commit_stub("candidate", "pass")
+        with tempfile.TemporaryDirectory() as tmp:
+            ev = guardrails_gate.run_evaluation("applicable", head, self.dir, {"PR_TITLE": "t"}, Path(tmp), 0.000001)
+        self.assertEqual((ev.outcome, ev.reason), ("ERROR", "extraction_timeout"))
+
+
+class GateInputTest(StubRepo):
+    def test_t05_base_without_policy(self) -> None:
+        base = self.commit_stub("applicable", "pass", policy=False)
+        head = self.commit_stub("candidate", "pass")
+        passed, ev, out = self.run_gate(base, head)
+        self.assertFalse(passed)
+        self.assertEqual(ev["applicable"].reason, "no_applicable_policy")
+        self.assertIn("event=guardrails_refused reason=no_applicable_policy", out)
+
+    def test_t05_base_without_the_directories(self) -> None:
+        (self.dir / "README.md").write_text("x\n", encoding="utf-8")
+        self.git("add", "-A")
+        self.git("commit", "-q", "-m", "bare")
+        base = self.git("rev-parse", "HEAD")
+        head = self.commit_stub("candidate", "pass")
+        passed, ev, _ = self.run_gate(base, head)
+        self.assertFalse(passed)
+        self.assertEqual(ev["applicable"].reason, "no_applicable_policy")
+
+    def test_short_or_missing_sha_refused(self) -> None:
+        head = self.commit_stub("candidate", "pass")
+        passed, _, out = self.run_gate(head[:7], head)
+        self.assertFalse(passed)
+        self.assertIn("reason=sha_not_full", out)
+
+    def test_t17_each_side_from_its_own_commit(self) -> None:
+        """BASE_SHA, HEAD_SHA and the synthetic merge commit (GITHUB_SHA) all differ;
+        the checked-out tree is the merge commit's, and neither side may use it."""
+        base = self.commit_stub("applicable", "pass")
+        head = self.commit_stub("candidate", "pass")
+        merge = self.commit_stub("merge", "fail")  # checked out, like GITHUB_SHA on pull_request
+        passed, ev, out = self.run_gate(base, head, GITHUB_SHA=merge)
+        self.assertTrue(passed, out)
+        self.assertEqual((ev["applicable"].sha, ev["candidate"].sha), (base, head))
+        self.assertIn("stub=applicable", ev["applicable"].stdout)
+        self.assertIn("stub=candidate", ev["candidate"].stdout)
+        self.assertNotIn("stub=merge", out)
+        self.assertIn(f"evaluation=applicable sha={base} outcome=PASS", out)
+        self.assertIn(f"evaluation=candidate sha={head} outcome=PASS", out)
+
+    def test_t17_merge_commit_as_head_refused(self) -> None:
+        base = self.commit_stub("applicable", "pass")
+        merge = self.commit_stub("merge", "pass")
+        passed, _, out = self.run_gate(base, merge, GITHUB_SHA=merge)
+        self.assertFalse(passed)
+        self.assertIn("reason=merge_commit_used", out)
+
+
+class SummaryTest(StubRepo):
+    def test_t21_summary_failure_keeps_the_result(self) -> None:
+        base = self.commit_stub("applicable", "pass")
+        head = self.commit_stub("candidate", "pass")
+        unwritable = str(self.dir / "no-such-dir" / "summary.md")
+        env = {"PR_TITLE": "t", "PR_BODY": "", "PR_LABELS": "[]", "BASE_SHA": base, "HEAD_SHA": head,
+               "GITHUB_STEP_SUMMARY": unwritable}
+        saved = {k: os.environ.get(k) for k in env}
+        os.environ.update(env)
+        try:
+            code, out = quiet(guardrails_gate.main, ["--repo", str(self.dir)])
+        finally:
+            for k, v in saved.items():
+                if v is None:
+                    os.environ.pop(k, None)
+                else:
+                    os.environ[k] = v
+        self.assertEqual(code, 0, out)
+        self.assertIn("event=guardrails_summary_failed", out)
+
+    def test_summary_written(self) -> None:
+        base = self.commit_stub("applicable", "pass")
+        head = self.commit_stub("candidate", "fail")
+        _, evaluations = quiet(guardrails_gate.gate, self.dir, {"PR_TITLE": "t", "BASE_SHA": base, "HEAD_SHA": head}, 20)[0]
+        path = self.dir / "summary.md"
+        guardrails_gate.write_summary(str(path), evaluations, False)
+        text = path.read_text(encoding="utf-8")
+        self.assertIn("### applicable", text)
+        self.assertIn("| G5 | **fail** |", text)
+
+    def test_m4_cell_escaping(self) -> None:
+        self.assertEqual(guardrails_gate._cell("a|b\nc<d"), "a\\|b c&lt;d")
+
+
+@unittest.skipUnless(shutil.which("git"), "git not installed")
+class A1CompatibilityTest(unittest.TestCase):
+    """T01: the gate runs A1's real evaluator and policy, extracted from the A1 commit,
+    with the workflow's arguments. It must answer 0 or 1, never 2."""
+
+    def setUp(self) -> None:
+        found = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{A1_COMMIT}^{{commit}}"], capture_output=True)
+        if found.returncode != 0:
+            self.fail(f"A1 commit {A1_COMMIT} not in this clone (CI needs fetch-depth: 0)")
+
+    def gate(self, base: str, head: str, title: str, body: str):
+        env = {"PR_TITLE": title, "PR_BODY": body, "PR_LABELS": "[]", "BASE_SHA": base, "HEAD_SHA": head,
+               "PATH": os.environ.get("PATH", "")}
+        (passed, evaluations), out = quiet(guardrails_gate.gate, ROOT, env, 60)
+        return passed, {ev.side: ev for ev in evaluations}, out
+
+    def test_t01_passing_pr(self) -> None:
+        passed, ev, out = self.gate(A1_COMMIT, A1_COMMIT, "docs(CVN-N017-EA-S02): note", "Story: CVN-N017-EA-S02\nRefs #4\n")
+        self.assertTrue(passed, out)
+        for side in ("applicable", "candidate"):
+            self.assertEqual(ev[side].exit_code, 0, out)
+            self.assertEqual(len(ev[side].results()), 6, out)
+
+    def test_t01_failing_pr(self) -> None:
+        passed, ev, out = self.gate(A1_COMMIT, A1_COMMIT, "docs(CVN-N017-EA-S02): note", "No Story line.\n")
+        self.assertFalse(passed)
+        for side in ("applicable", "candidate"):
+            self.assertEqual((ev[side].exit_code, ev[side].outcome), (1, "FAIL"), out)
+        failing = {rule for rule, result, _ in ev["applicable"].results() if result == "fail"}
+        self.assertEqual(failing, {"G2"})
+
+    def test_t01_missing_input_is_error(self) -> None:
+        env = {"PR_TITLE": "t", "BASE_SHA": A1_COMMIT, "HEAD_SHA": A1_COMMIT, "PATH": os.environ.get("PATH", "")}
+        with tempfile.TemporaryDirectory() as tmp:
+            ev, = [guardrails_gate.run_evaluation("applicable", A1_COMMIT, ROOT, {**env, "PR_LABELS": "not json"}, Path(tmp), 60)]
+        self.assertEqual((ev.exit_code, ev.outcome), (2, "ERROR"))
+
+if __name__ == "__main__":
+    unittest.main()
diff --git a/scripts/tests/test_hygiene.py b/scripts/tests/test_hygiene.py
index 4a6ed15..10c1b9d 100644
--- a/scripts/tests/test_hygiene.py
+++ b/scripts/tests/test_hygiene.py
@@ -113,9 +113,10 @@ class PolicyRenderTest(TempTree):

 class PrivateFilesTest(unittest.TestCase):
     def test_private_files(self) -> None:
+        # T14 (A2): every .env.* is private, the example file is env.example.
         bad = ["local/bundle/panel.yaml", "deploy/clients.yaml", "x/clients-prod.yml", ".env", "config/.env.prod",
-               "data/areopagus.sqlite", "areopagus.db", "a.sqlite-wal"]
-        good = [".env.example", "documentation/local-files.md", "src/areopagus/clients.py", "localdir/x", "README.md"]
+               ".env.example", ".env.local", "data/areopagus.sqlite", "areopagus.db", "a.sqlite-wal"]
+        good = ["env.example", "documentation/local-files.md", "src/areopagus/clients.py", "localdir/x", "README.md"]
         self.assertEqual(hygiene.check_private_files(ROOT, bad, POLICY), bad)
         self.assertEqual(hygiene.check_private_files(ROOT, good, POLICY), [])

diff --git a/scripts/tests/test_obs_check.py b/scripts/tests/test_obs_check.py
new file mode 100644
index 0000000..3e5fea2
--- /dev/null
+++ b/scripts/tests/test_obs_check.py
@@ -0,0 +1,124 @@
+"""The obs-check probe checker (A2 plan §3.3.5, §7 T11, §13 C3 T19-T20).
+
+Stub commands stand for the private tooling's ``GOV_OBS_CHECK``.
+"""
+
+from __future__ import annotations
+
+import contextlib
+import io
+import os
+import shutil
+import subprocess
+import sys
+import tempfile
+import unittest
+from pathlib import Path
+
+from scripts import gov_probe
+
+ROOT = Path(__file__).resolve().parents[2]
+STALE_ID = "0b6f8f9e-4c1a-4d3e-9a63-2f1c7d5e8b10"
+
+STUB = '''import sys, time
+args = sys.argv[1:]
+probe_id = args[args.index("--probe-id") + 1] if "--probe-id" in args else "none"
+mode = "{mode}"
+if mode == "echo":
+    print("event=governance_probe result=found probe_id=" + probe_id); sys.exit(0)
+if mode == "chatty":
+    print("querying https://loki.example.invalid/api with payload {{x}}")
+    print("event=governance_probe result=found probe_id=" + probe_id)
+    print("debug: secret-looking-noise", file=sys.stderr); sys.exit(0)
+if mode == "other":
+    print("event=governance_probe result=found probe_id={stale}"); sys.exit(0)
+if mode == "malformed":
+    print("event=governance_probe result=found probe_id=not-a-uuid"); sys.exit(0)
+if mode == "silent":
+    sys.exit(0)
+if mode == "notfound":
+    print("event=governance_probe result=not_found probe_id=" + probe_id); sys.exit(1)
+if mode == "echo_nonzero":
+    print("event=governance_probe result=found probe_id=" + probe_id); sys.exit(3)
+if mode == "hang":
+    time.sleep(30)
+'''
+
+
+class ProbeTest(unittest.TestCase):
+    def setUp(self) -> None:
+        self.dir = Path(tempfile.mkdtemp())
+
+    def tearDown(self) -> None:
+        shutil.rmtree(self.dir)
+
+    def command(self, mode: str) -> list[str]:
+        path = self.dir / f"{mode}.py"
+        path.write_text(STUB.format(mode=mode, stale=STALE_ID), encoding="utf-8")
+        return [sys.executable, str(path)]
+
+    def probe(self, mode: str, timeout: float = 10) -> tuple[int, str]:
+        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
+            code = gov_probe.probe(self.command(mode), timeout)
+        return code, err.getvalue()
+
+    def test_expected_id_found_passes(self) -> None:
+        self.assertEqual(self.probe("echo")[0], 0)
+
+    def test_refusals(self) -> None:
+        cases = {
+            "other": "probe_not_confirmed",      # T19: valid but different id (a replayed old success)
+            "malformed": "probe_not_confirmed",
+            "silent": "probe_not_confirmed",     # exit 0 without a probe line
+            "notfound": "probe_failed_exit_1",
+            "echo_nonzero": "probe_failed_exit_3",
+        }
+        for mode, reason in cases.items():
+            with self.subTest(mode=mode):
+                code, err = self.probe(mode)
+                self.assertEqual(code, 2)
+                self.assertIn(f"event=gov_refused capability=obs-check reason={reason}", err)
+
+    def test_m3_only_event_lines_are_forwarded(self) -> None:
+        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
+            code = gov_probe.probe(self.command("chatty"), 10)
+        self.assertEqual(code, 0)
+        self.assertNotIn("example.invalid", out.getvalue())
+        self.assertNotIn("noise", err.getvalue())
+        self.assertIn("event=governance_probe result=found", out.getvalue())
+
+    def test_t20_outer_timeout(self) -> None:
+        code, err = self.probe("hang", timeout=1)
+        self.assertEqual(code, 2)
+        self.assertIn("reason=timeout", err)
+
+    def test_ids_are_unique(self) -> None:
+        seen = set()
+        for _ in range(3):
+            with contextlib.redirect_stdout(io.StringIO()) as out:
+                self.assertEqual(gov_probe.probe(self.command("echo"), 10), 0)
+            seen.add(out.getvalue().strip().split("probe_id=")[-1])
+        self.assertEqual(len(seen), 3)
+
+
+@unittest.skipUnless(shutil.which("bash"), "bash not installed")
+class GovShTest(unittest.TestCase):
+    """gov.sh routes obs-check through the probe checker."""
+
+    def test_gov_sh_obs_check(self) -> None:
+        with tempfile.TemporaryDirectory() as tmp:
+            for mode, expected in (("echo", 0), ("silent", 2)):
+                stub = Path(tmp) / f"{mode}.py"
+                stub.write_text(STUB.format(mode=mode, stale=STALE_ID), encoding="utf-8")
+                env = {**os.environ, "GOV_DIR": tmp, "GOV_OBS_CHECK": f"{sys.executable} {stub}",
+                       "PYENV_VERSION": os.environ.get("PYENV_VERSION", "")}
+                if not env["PYENV_VERSION"]:
+                    env.pop("PYENV_VERSION")
+                proc = subprocess.run(["bash", str(ROOT / "scripts/gov.sh"), "obs-check"], env=env,
+                                      capture_output=True, text=True)
+                with self.subTest(mode=mode):
+                    self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
+
+
+if __name__ == "__main__":
+    unittest.main()
diff --git a/scripts/tests/test_selfjudge.py b/scripts/tests/test_selfjudge.py
new file mode 100644
index 0000000..d79aec5
--- /dev/null
+++ b/scripts/tests/test_selfjudge.py
@@ -0,0 +1,207 @@
+"""Guardrails judge themselves (A2 plan §3.3.2, §7 T06-T09, §13 C4 T18).
+
+T06 injects two policies into the real G5 rule with the same changed paths. T07-T09
+run the gate on temporary git histories whose base holds the real evaluator and
+policy. T18 reuses an evidence block after the base moved.
+"""
+
+from __future__ import annotations
+
+import contextlib
+import copy
+import io
+import os
+import shutil
+import subprocess
+import tempfile
+import unittest
+from pathlib import Path
+
+from scripts import guardrails, guardrails_gate
+from scripts.guardrails import PullRequest
+from scripts.tests import test_rules as rules
+
+POLICY = guardrails.load_policy()
+ROOT = Path(__file__).resolve().parents[2]
+STORY = "CVN-N017-EA-S02"
+GIT_ENV = {
+    "GIT_AUTHOR_NAME": "test",
+    "GIT_AUTHOR_EMAIL": "test@example.invalid",
+    "GIT_COMMITTER_NAME": "test",
+    "GIT_COMMITTER_EMAIL": "test@example.invalid",
+}
+
+
+def weakened(policy: dict, *removed: str) -> dict:
+    copy_ = copy.deepcopy(policy)
+    prefixes = copy_["paths"]["sensitive"]["prefixes"]
+    copy_["paths"]["sensitive"]["prefixes"] = [p for p in prefixes if p not in removed]
+    return copy_
+
+
+def weakened_text(*removed: str) -> str:
+    text = guardrails.POLICY_PATH.read_text(encoding="utf-8")
+    for prefix in removed:
+        line = f'  "{prefix}",\n'
+        assert text.count(line) >= 1, prefix
+        start = text.index("[paths.sensitive]")
+        cut = text.index(line, start)
+        text = text[:cut] + text[cut + len(line):]
+    return text
+
+
+class NoEvidenceRepo:
+    def show(self, rev: str, path: str) -> None:
+        return None
+
+    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
+        return False
+
+    def changed_files(self, old: str, new: str) -> list[str]:
+        return []
+
+    def merges(self, old: str, new: str) -> list[str]:
+        return []
+
+    def changes(self, base: str, head: str) -> list:
+        return []
+
+
+class PolicyInjectionTest(unittest.TestCase):
+    """T06: same changed paths, two policies, different G5 answers; the gate refuses."""
+
+    def test_t06(self) -> None:
+        pr = PullRequest(f"chore({STORY}): x", f"Story: {STORY}\nRefs #4\n", (), "b" * 40, "d" * 40)
+        paths = ["scripts/guardrails.py"]
+        applicable = guardrails.rule_g5(POLICY, pr, NoEvidenceRepo(), paths)
+        candidate = guardrails.rule_g5(weakened(POLICY, "scripts/"), pr, NoEvidenceRepo(), paths)
+        self.assertFalse(applicable.ok, applicable.detail)
+        self.assertTrue(candidate.ok, candidate.detail)
+        outcome = lambda r: "PASS" if r.ok else "FAIL"  # noqa: E731
+        self.assertFalse(guardrails_gate.combine([("applicable", outcome(applicable)), ("candidate", outcome(candidate))]))
+
+
+@unittest.skipUnless(shutil.which("git"), "git not installed")
+class GitHistory(unittest.TestCase):
+    def setUp(self) -> None:
+        self.dir = Path(tempfile.mkdtemp())
+        self.git("init", "-q", "-b", "main")
+
+    def tearDown(self) -> None:
+        shutil.rmtree(self.dir)
+
+    def git(self, *args: str) -> str:
+        return subprocess.run(
+            ["git", *args], cwd=self.dir, env={**os.environ, **GIT_ENV}, capture_output=True, text=True, check=True
+        ).stdout.strip()
+
+    def write(self, rel: str, text: str) -> None:
+        path = self.dir / rel
+        path.parent.mkdir(parents=True, exist_ok=True)
+        path.write_text(text, encoding="utf-8")
+
+    def commit(self, message: str) -> str:
+        self.git("add", "-A")
+        self.git("commit", "-q", "-m", message)
+        return self.git("rev-parse", "HEAD")
+
+
+class SelfJudgeGitTest(GitHistory):
+    """T07-T09: the base holds the real evaluator and policy."""
+
+    def setUp(self) -> None:
+        super().setUp()
+        self.write("README.md", "x\n")
+        self.write("scripts/guardrails.py", (ROOT / "scripts/guardrails.py").read_text(encoding="utf-8"))
+        self.write(guardrails.POLICY_REPO_PATH, guardrails.POLICY_PATH.read_text(encoding="utf-8"))
+        self.base = self.commit("base")
+        self.git("checkout", "-q", "-b", "feature")
+
+    def gate(self, head: str, title: str):
+        env = {"PR_TITLE": title, "PR_BODY": f"Story: {STORY}\nRefs #4\n", "PR_LABELS": "[]",
+               "BASE_SHA": self.base, "HEAD_SHA": head, "PATH": os.environ.get("PATH", "")}
+        with contextlib.redirect_stdout(io.StringIO()) as out:
+            passed, evaluations = guardrails_gate.gate(self.dir, env, 60)
+        return passed, {ev.side: ev for ev in evaluations}, out.getvalue()
+
+    def g5(self, evaluation: guardrails_gate.Evaluation) -> str:
+        return {rule: result for rule, result, _ in evaluation.results()}["G5"]
+
+    def weaken(self, *removed: str) -> str:
+        self.write(guardrails.POLICY_REPO_PATH, weakened_text(*removed))
+        evaluator = self.dir / "scripts/guardrails.py"
+        evaluator.write_text(evaluator.read_text(encoding="utf-8") + "\n# weakened\n", encoding="utf-8")
+        return self.commit("weaken")
+
+    def test_t07_policy_file_is_itself_protected(self) -> None:
+        passed, ev, out = self.gate(self.weaken("scripts/"), f"chore({STORY}): weaken")
+        self.assertFalse(passed)
+        self.assertEqual((ev["applicable"].outcome, self.g5(ev["applicable"])), ("FAIL", "fail"), out)
+        self.assertEqual((ev["candidate"].outcome, self.g5(ev["candidate"])), ("FAIL", "fail"), out)
+
+    def test_t08_weakened_candidate_still_judged_by_applicable(self) -> None:
+        passed, ev, out = self.gate(self.weaken("scripts/", ".github/"), f"chore({STORY}): weaken")
+        self.assertEqual(ev["candidate"].outcome, "PASS", out)
+        self.assertEqual((ev["applicable"].outcome, self.g5(ev["applicable"])), ("FAIL", "fail"), out)
+        self.assertFalse(passed)
+
+    def test_t09_legitimate_change_passes(self) -> None:
+        self.write("documentation/notes.md", "A note.\n")
+        passed, ev, out = self.gate(self.commit("notes"), f"docs({STORY}): notes")
+        self.assertTrue(passed, out)
+        self.assertEqual((ev["applicable"].outcome, ev["candidate"].outcome), ("PASS", "PASS"))
+
+
+class StaleEvidenceTest(GitHistory):
+    """T18: an evidence block reused after the base moved and the branch was updated."""
+
+    def setUp(self) -> None:
+        super().setUp()
+        self.write("README.md", "x\n")
+        self.base = self.commit("base")
+        self.git("checkout", "-q", "-b", "feature")
+        self.write("scripts/tool.py", "VALUE = 1\n")
+        self.write(rules.PLAN, rules.dossier("Plan text"))
+        self.write(rules.PR_DOSSIER, rules.dossier("PR review text", "## Verdict\n\n**Verdict**:\n"))
+        self.reviewed = self.commit("change")
+        self.write(rules.PR_DOSSIER, rules.dossier("PR review text", rules.VERDICT_PASSED))
+        self.head = self.commit("verdict")
+        self.block = rules.evidence(
+            reviewed_base_sha=f'"{self.base}"',
+            reviewed_head_sha=f'"{self.reviewed}"',
+            dossier_sha256=f'"{rules.digest(rules.dossier("PR review text"))}"',
+        )
+
+    def g5(self, base: str, head: str) -> guardrails.Result:
+        pr = PullRequest(f"feat({rules.STORY}): x", rules.body(self.block), (), base, head)
+        results = guardrails.evaluate(POLICY, pr, guardrails.GitRepo(self.dir))
+        return {r.rule: r for r in results}["G5"]
+
+    def move_main(self) -> str:
+        self.git("checkout", "-q", "main")
+        self.write("scripts/other.py", "OTHER = 1\n")
+        new_base = self.commit("main moves")
+        self.git("checkout", "-q", "feature")
+        return new_base
+
+    def test_t18_control_valid_before_the_base_moves(self) -> None:
+        result = self.g5(self.base, self.head)
+        self.assertTrue(result.ok, result.detail)
+
+    def test_t18_rebased_branch_invalidates_the_evidence(self) -> None:
+        new_base = self.move_main()
+        self.git("rebase", "-q", "main")
+        result = self.g5(new_base, self.git("rev-parse", "HEAD"))
+        self.assertFalse(result.ok)
+        self.assertIn("not an ancestor", result.detail)
+
+    def test_t18_merged_base_invalidates_the_evidence(self) -> None:
+        new_base = self.move_main()
+        self.git("merge", "-q", "--no-edit", "main")
+        result = self.g5(new_base, self.git("rev-parse", "HEAD"))
+        self.assertFalse(result.ok)
+        self.assertIn("merge commit", result.detail)
+
+
+if __name__ == "__main__":
+    unittest.main()
diff --git a/scripts/tests/test_settings.py b/scripts/tests/test_settings.py
new file mode 100644
index 0000000..82ab7c3
--- /dev/null
+++ b/scripts/tests/test_settings.py
@@ -0,0 +1,102 @@
+"""Claude Code deny rules and the setup record (A2 plan §7 T12-T13, §13 C2 T22).
+
+Claude Code matches rules itself; these static tests model its documented behaviour
+(https://code.claude.com/docs/en/permissions, checked 2026-12-23): ``*`` matches any
+text including spaces, the rule matches the whole subcommand, and a compound command
+is split on ``&&``, ``||``, ``;``, ``|``, ``|&``, ``&`` and newlines, a deny rule
+applying when any subcommand matches. The live check in Claude Code is T16.
+"""
+
+from __future__ import annotations
+
+import fnmatch
+import json
+import re
+import unittest
+from pathlib import Path
+
+ROOT = Path(__file__).resolve().parents[2]
+SETTINGS = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
+DENY = SETTINGS["permissions"]["deny"]
+
+
+def rules(tool: str) -> list[str]:
+    prefix = f"{tool}("
+    return [r[len(prefix):-1] for r in DENY if r.startswith(prefix) and r.endswith(")")]
+
+
+def read_denied(path: str) -> bool:
+    return any(fnmatch.fnmatchcase(f"./{path}", pattern) for pattern in rules("Read"))
+
+
+SEPARATORS = re.compile(r"\|&|&&|\|\||;|\||&|\n")
+
+
+def bash_denied(command: str) -> bool:
+    subcommands = [part.strip() for part in SEPARATORS.split(command) if part.strip()]
+    return any(fnmatch.fnmatchcase(sub, pattern) for sub in subcommands for pattern in rules("Bash"))
+
+
+class EnvReadRulesTest(unittest.TestCase):
+    """T12."""
+
+    def test_rules_present(self) -> None:
+        self.assertIn("Read(./.env)", DENY)
+        self.assertIn("Read(./.env.*)", DENY)
+
+    def test_env_files_denied(self) -> None:
+        for path in (".env", ".env.local", ".env.production", ".env.test.local", ".env.example"):
+            with self.subTest(path=path):
+                self.assertTrue(read_denied(path))
+
+    def test_example_file_allowed(self) -> None:
+        self.assertFalse(read_denied("env.example"))
+        self.assertTrue((ROOT / "env.example").is_file())
+        self.assertFalse((ROOT / ".env.example").exists())
+
+
+class PushRulesTest(unittest.TestCase):
+    """T13."""
+
+    def test_pushes_to_main_denied(self) -> None:
+        for command in ("git push origin main", "git push -f origin main", "git push origin HEAD:main",
+                        "git push origin x:main", "git push --force-with-lease origin main",
+                        # B2 of the pr_review of PR #7: any remote, any position, several refspecs
+                        "git push upstream main", "git push origin feature main", "git push origin main --force",
+                        "git push upstream feature main --tags", "git push origin +main", "git push origin +x:main",
+                        "git push origin HEAD:refs/heads/main", "git push -u upstream feature:main",
+                        "echo ok && git push upstream main"):
+            with self.subTest(command=command):
+                self.assertTrue(bash_denied(command))
+
+    def test_branch_push_followed_by_main_allowed(self) -> None:
+        for command in ("git push -u origin chore/x && gh pr create --base main",
+                        "git push -u origin chore/cvn-n017-ea-s02-github-governance",
+                        "git push origin chore/main-fix", "git push origin main-fix",
+                        "git push -u upstream chore/x; gh pr create --base main --title x"):
+            with self.subTest(command=command):
+                self.assertFalse(bash_denied(command))
+
+    def test_merge_and_ruleset_calls_denied(self) -> None:
+        for command in ("gh pr merge 7 --squash", "gh pr merge 7 --admin", "gh api repos/x/y/rulesets",
+                        "gh api repos/x/y/branches/main/protection", "gh ruleset list"):
+            with self.subTest(command=command):
+                self.assertTrue(bash_denied(command))
+
+
+class SetupRecordTest(unittest.TestCase):
+    """T22: the target configuration provides the pre-change capture."""
+
+    def test_capture_table(self) -> None:
+        text = (ROOT / "documentation/process/GITHUB_SETUP.md").read_text(encoding="utf-8")
+        self.assertIn("| Setting | Before | Target | Observed |", text)
+        for row in ("Rulesets on this repository", "Merge methods", "Actions workflow permissions", "Dependabot",
+                    "Secret scanning, push protection", "CodeRabbit"):
+            with self.subTest(row=row):
+                self.assertRegex(text, re.compile(r"^\| " + re.escape(row), re.MULTILINE))
+        self.assertIn("**disable** the A2 ruleset", text)
+        self.assertIn("Capture before any change", text)
+
+
+if __name__ == "__main__":
+    unittest.main()
````

## 7. Question for the committee

1. Is B1 closed: can an incomplete, duplicated, unknown or malformed result set, or any non-`PASS` side, still contribute to a gate `PASS`?
2. Is B2 closed: is every push targeting `main` that the A1 rules denied still denied, independently of the remote name and refspec position, with the branch-push-and-PR-creation case allowed?
3. Are the corrections M1–M4 adequate, and does any change since revision 1 alter what was accepted (three-SHA rule, probe contract, R10 mitigation, departures)?

---

## Verdict

**Verdict**: `PASSED` · **Date**: 2026-12-23 · **Committee session**: `0813e09d` (owner's manual review, not recorded in the governance tooling) · **Meeting**: not recorded

**Blockers**: none. B1 and B2 from session `9c42415c` are closed; M1–M4 accepted; M5 (CI on the final head) remains a pre-merge verification. Residual notes: M3 output filtering checks syntax only (an explicit list of allowed fields later); R10 acceptable with the owner checklist. The applicable-and-candidate gate, A1 compatibility, three-SHA separation, probe correlation, timeout handling and documented residual risks are accepted.

**Owner decision**: pending.

**Waiver**:
