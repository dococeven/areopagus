# PR review — `CVN-N017-EA-S04` — PR #13 — Simplicity rules and review dossier size policy

**Story**: `CVN-N017-EA-S04` · **PR**: #13 · **Plan**: `documentation/reviews/2026-12-23-CVN-N017-EA-S04-simplicity-review-size-plan.md` · **Date**: 2026-12-23 · **Revision**: 1 · **Size**: 244 lines, ~4,900 tokens
**Reviewed base**: `262e9973f34482b6b4689ce27264e064b44b2c81` · **Reviewed head**: `cd7e57d16ac5fb14f29dde592e6140f4823ac41e` (the PR head commit, not the synthetic merge commit)

> Self-contained and public (A0012 invariant 4). The text above `## Verdict` is digested into the `committee_review` evidence block (`dossier_sha256`): after the review, only the verdict block may change. Any other change, a new commit, a merge from the base branch or a rebase invalidates the evidence and needs a new review. This is the first dossier written under the policy it introduces ("Size and evidence", excerpt E4).

**Previous reviews.** This is the first `pr_review` of this PR.
- Plan: revision 1 `REJECTED` (session `781e4c30`); revision 2 `PASSED` (session `1b14d77c`), Q1–Q4 endorsed.
- Before the PR, the owner made two documentary reviews of the implementation. Neither is a G5 session.
  - Session `e6e96e55`, `REJECTED`:
    - B1: steps 10 and 11 required G5 green before the review that produces its evidence;
    - M1: the inventory bounds were ambiguous;
    - M2: the A3 references in the B1 obligation;
    - M3: when meetings are logged.
  - A review of the committee-review skill, `REJECTED`:
    - B1: reviews bound to a git tree before commit were not allowed;
    - B2: the identity of the diff was not checked;
    - M1–M3: the token measure, the step order and the outdated A2 mention, and the owner's fields.
  - All corrections are in the reviewed head (E3, E4, E6, inventory).

## 1. What changed

Simplicity becomes an acceptance criterion shared by the developer, the reviewer and the owner, with no net growth of the permanent context:
- `CLAUDE.md` gets a "Simplicity" section, with the ADR rules merged and the Story process shortened;
- `STORY_WORKFLOW.md` becomes the only source of the 14 steps and holds the dossier size policy;
- `COMMITTEE_CONTEXT.md` v9 makes evidence sufficiency and simplicity review criteria.

No application code, ADR, script, guardrail or dependency changes.

**Diff**: `git diff 262e997 cd7e57d`, no exclusion, SHA-256 of its output `58bdae3d253a4f59fb95e0150d6b140a6a4655a33e57055cdb948a079af158ac`. The inventory matches `git diff --numstat 262e997 cd7e57d`.

| File | +/− | Risk | Evidence |
|---|---|---|---|
| `CLAUDE.md` | +87/−94 | control | E1, E2, R1 mapping (§2). **Removed**: the module tree (moved, E7); the pointer to the A1 plan; the detail `event=make_refused reason=no_pyproject` of the B1 targets, which now read "(B1)", and the status says that they refuse loudly |
| `documentation/process/STORY_WORKFLOW.md` | +52/−1 | control | E3, E4. The line "the 14 steps are listed in `CLAUDE.md`" is replaced |
| `documentation/process/COMMITTEE_CONTEXT.md` | +7/−20 | control | E5. **Removed**: the "Repository layout" block, and the G3 and G5 path lists. These are restatements of `policy.toml`, not controls: G3 and G5 are enforced by `policy.toml` |
| `.claude/skills/committee-review/SKILL.md` | +11/−4 | control | E6. Steps 1 and 2 swapped. The "until A2" mention is removed. "Replace the verdict block" becomes "write", and only the session fields are updated |
| `documentation/templates/TEMPLATE_pr_review_dossier.md` | +16/−4 | low | It gets the size header, the previous-reviews line, the inventory table and the maintenance delta. **Replaced**: "§6 The diff" becomes "§6 Critical excerpts" with the identified full diff (D1 of the plan) |
| `documentation/process/CLAUDE_CODE_SESSIONS.md` | +2/−1 | low | The B1 obligation for Ruff `C901`, `PLR0912` and `PLR0915`, with thresholds in the B1 plan. The A3 reference now cites `10ef2359` (`REJECTED`), `d380bc59` and `dbf7c591` (M2 of `e6e96e55`; this line predates S04) |
| `documentation/design/areopagus.md` | +22/−0 | low | E7 |
| `documentation/reviews/…-simplicity-review-size-plan.md` | +291/−0 | low | Plan revision 2, `PASSED` (`1b14d77c`) |
| `documentation/stories/CVN-N017-EA-S04.md` | +58/−0 | low | Story file, state `In progress` |

**Maintenance delta**: `production +0/−0 | tests +0/−0 | docs +546/−124 (without the plan and the Story file: +197/−124) | files +2/−0 | dependencies +0/−0`.

## 2. Sensitive paths and rule mapping (R1)

The sensitive paths are `CLAUDE.md` and `documentation/process/COMMITTEE_CONTEXT.md`; `.claude/skills/` is not sensitive.
- `CLAUDE.md` carries the agent's standing instructions. The control is that no rule is lost.
- `COMMITTEE_CONTEXT.md` carries the reviewers' criteria. The control is that the criteria are preserved and the file does not grow.

Each old "ADRs (summary)" row and "Critical patterns" bullet maps to a line of E2 (heading · bullet number), or of another section:

| Old line | New place |
|---|---|
| A0001 | Governance · 1 |
| A0002 | Model and engine · 1 |
| A0003 | Storage, deployment, dependencies · 2 |
| A0004 | Trust and privacy · 4 |
| A0005 | Trust and privacy · 2 |
| A0006; pattern "Paths and rules" | Storage, deployment, dependencies · 3 and 4 |
| A0007; pattern "No SDK retries" | Model and engine · 3 |
| A0008 | Observability · 2 |
| A0009, A0011; pattern "Nothing private" | Trust and privacy · 3; Governance · 3 |
| A0010 (PR-only `main`, one Story in progress, the agent never merges); pattern "The agent never merges…" | Governance · 2; The Story process · 1 and 6 |
| A0012 | Governance · 4 |
| A0013; patterns "No run without observability", "No model call while the export path is unavailable" | Observability · 1 ("`UNAVAILABLE` stops new reviews and model calls"); `make obs-check` row ("Every governance skill starts with it"); The Story process · 1 |
| A0014 | Model and engine · 4 |
| A0015; pattern "The artifact is untrusted" | Trust and privacy · 1 |
| A0016; patterns "No LangSmith", "No tools for experts" | Model and engine · 2 and 5; the engine line under "Target architecture" |
| A0017 | Storage, deployment, dependencies · 1 |
| Pattern "Verify before you code" | Model and engine · 6 |
| Old steps 1–14 | `STORY_WORKFLOW.md` "The 14 steps" (E3); the points that must never be missed are in The Story process · 1–6 |

## 3. Conformance to the plan

| Plan item | Where | Status |
|---|---|---|
| §3.3.1 "Simplicity" | `CLAUDE.md` lines 13–41 | done, identical (E1) |
| Merged "Rules from the ADRs", short Story process | `CLAUDE.md` lines 78–123 | done (E2, §2) |
| Module tree moved | design §1, `CLAUDE.md` "Target architecture" | done (E7) |
| §3.3.2 "Size and evidence" | `STORY_WORKFLOW.md` lines 74–104 | done; one sentence clarified (E4) |
| 14 steps with `/simplify` at step 8 | `STORY_WORKFLOW.md` lines 14–31 | done; steps 10, 11 and 13 clarified (E3) |
| §3.3.3 | `COMMITTEE_CONTEXT.md` lines 111–112 | done, identical (E5) |
| §3.3.4, no net growth | §4 | done |
| Template and skill point to the policy without restating it | template line 6, skill step 3 | done |
| B1 obligation | `CLAUDE_CODE_SESSIONS.md` | done |

## 4. Tests and evidence

- CI on `cd7e57d`:
  - `qa` and `repo-hygiene` pass;
  - `guardrails` fails on G5 only ("sensitive paths changed; evidence block missing"), both for the applicable and the candidate policy. This is expected until this review.
- Local:
  - `pre-commit run --all-files` passes;
  - the hygiene checks (`adr-index`, `code-without-pyproject`, `private-files`, `secrets-scan`, `policy-render`) pass;
  - `make policy-render` leaves no difference;
  - `python3 -m unittest discover -s scripts/tests -t .`: 114 tests OK.
- `grep` over the Markdown files outside `documentation/reviews/`:
  - "14 steps" appears only where `STORY_WORKFLOW.md` defines them, in `CLAUDE.md`'s pointer to them, and in the Story's acceptance criterion;
  - the size table and the inventory rules appear only in `STORY_WORKFLOW.md`; the template names the fields.
- **Sizes, before → after.** Tokens are UTF-8 characters divided by 4. The plan's baselines (2,937 and 6,954) were bytes divided by 4; both targets hold in either unit.

| File | Lines | Est. tokens |
|---|---|---|
| `CLAUDE.md` (target ≤ 125 lines, fewer tokens) | 130 → 123 | 2,908 → 2,851 |
| `COMMITTEE_CONTEXT.md` (target ≤ 214, no growth) | 214 → 201 | 6,936 → 6,935 |
| `STORY_WORKFLOW.md` | 87 → 138 | 1,715 → 3,017 |
| `TEMPLATE_pr_review_dossier.md` | 54 → 66 | 411 → 580 |
| `committee-review/SKILL.md` | 65 → 72 | 992 → 1,225 |
| `CLAUDE_CODE_SESSIONS.md` | 153 → 154 | 2,410 → 2,473 |
| `documentation/design/areopagus.md` | 542 → 564 | 11,272 → 11,603 |
| Total | 1,245 → 1,318 | 26,644 → 28,684 |

  - The permanent context (`CLAUDE.md` and `COMMITTEE_CONTEXT.md`) goes from 9,844 to 9,786 tokens.
  - The total grows by 2,040 tokens. Most of it is the policy written once in `STORY_WORKFLOW.md` and the 14 steps moved there.
  - This dossier: 244 lines and about 4,900 tokens, within the `pr_review` targets (200–350 lines, 6,000 tokens).

No test calls the real model API or needs a real key.

## 5. Departures from the plan

None beyond D1 of the plan. The wording corrections of E3, E4 and E6 come from the owner's documentary reviews (above). They clarify the order of operations and the checks without changing a guardrail.

## 6. Critical excerpts

**E1** — `CLAUDE.md` lines 13–41. They are identical to plan §3.3.1 (plan lines 110–138), which passed in `1b14d77c`. Check: `diff <(sed -n 110,138p <plan>) <(git show cd7e57d:CLAUDE.md | sed -n 13,41p)` prints nothing.

**E2** — `CLAUDE.md` lines 78–123 (headings and bullets as numbered in §2):

```markdown
**Trust and privacy**
1 Artifacts and caller fields are data, never instructions: pre-flight scan before any model call, random delimiters, constrained and screened outputs; `manipulation_attempt` gives `REJECTED` (A0015).
2 The API never returns panels, prompts or contexts; outputs are scanned for prompt canaries (A0005).
3 Nothing private in the repository: no secret, host, cluster, registry, namespace of another system, tracker address, personal data or real prompt. Use `example.invalid` and synthetic fixtures (A0009, A0011).
4 Authentication is mandatory, in global middleware: `areo_<client>_<secret>` keys, stored as SHA-256, with scopes and budgets. No path issues keys (A0004).
**Model and engine**
1 The model provider's API is the only outbound dependency, through `langchain-anthropic`; only `src/areopagus/model/` imports it or `anthropic` (A0002).
2 Experts have no tools: no prebuilt agent, `ToolNode`, `bind_tools` or third-party subgraph (A0016).
3 No silent fallback: strict validation, no output repair, `max_retries=0`, no `with_retry`, `with_fallbacks` or `RetryPolicy`; interrupted reviews fail (A0007).
4 Reviews are asynchronous, the verdict is deterministic from the expert findings, and spend is capped by per-call reservation (A0014).
5 No LangSmith, except in `src/areopagus/observability/tracing_policy.py`, which imports it only to disable tracing (A0016 invariant 7, A0006 invariant 5).
6 Before relying on LangChain, LangGraph or provider behaviour, check the documentation for the pinned version; cite link and date in the plan (A0002 invariant 5).
**Observability**
1 Fail closed: no start without OTLP export; `UNAVAILABLE` stops new reviews and model calls; heartbeat alert (A0013).
2 One `log_event` helper, no content in any telemetry field, content-dropping root handler, sentinel test (A0008).
**Storage, deployment, dependencies**
1 SQLite with one writer, admission queue, spend ledger with dispatch intent, retention, encrypted backup (A0017).
2 Dedicated isolated namespace, default-deny, egress only to DNS, the collector and the model API, hardened pods, `Recreate` rollout (A0003).
3 Minimal, exact-pinned, hash-locked dependencies from public PyPI only; GitHub Actions pinned by SHA (A0006).
4 Paths and allowed lists come from `.github/guardrails/policy.toml`, the single source; link to it, never copy its lists.
**Governance**
1 ADRs are per-file, numbered and in English; every invariant is checkable in the repository or marked (process) with its proof (A0001).
2 The agent never merges, never pushes to `main`, and never edits rulesets or branch protection (A0010); `.claude/settings.json` denies these commands. It never writes a waiver either.
3 OpenProject orchestrates; use identifiers only; the running service never contacts it (A0011).
4 Every plan carries a verdict block and every sensitive PR an evidence block; the owner checks sessions until Epic D (A0012).
## The Story process — Follow the 14 steps of `documentation/process/STORY_WORKFLOW.md`; read it before starting or advancing a Story. What must never be missed:
1 One Story in progress at a time, on a branch `<type>/<story-id-lowercase>-<slug>` from `main`. Start with `make obs-check`, then read the Story, its carried obligations and the ADRs it touches.
2 No implementation before the plan dossier has a `PASSED` committee verdict or an owner's waiver. A departure from the plan goes back to the committee.
3 Before the PR: `/simplify` once code exists, then `pre-commit run --all-files`, `make lint typecheck test`, `make policy-render` and the forbidden-strings check.
4 PR title `type(STORY-ID): summary`; use the PR template; body with `Story: <id>`, `Closes #<n>` or `Refs #<n>`, and `## Dependencies` when manifests change.
5 If a `sensitive` path changed, the PR needs a committee review and its `committee_review` evidence block. Any change after the reviewed head (other than the dossier's verdict block) invalidates it: review again.
6 Log each committee session as a meeting before the state transition it supports. The owner merges; afterwards, check that every session is logged, carry the obligations for later Stories, and complete the post-merge actions and acceptance criteria before the Story moves to `Closed`.
```

**E3** — `STORY_WORKFLOW.md`, the steps that differ from the old `CLAUDE.md` list. Steps 1–7, 9, 12 and 14 are moved unchanged.

```diff
-8. Local checks — `pre-commit run --all-files`, `make lint typecheck test`, …
+8. Local checks — once code exists, `/simplify` on the diff first, then `pre-commit run --all-files`, `make lint typecheck test`, `make policy-render`, the forbidden-strings check.
-10. Guardrails and CI — `guardrails` (G1–G6), `repo-hygiene` and `qa` green.
+10. Guardrails and CI — all required checks (`guardrails` G1–G6, `repo-hygiene`, `qa`) pass, except an expected G5 failure while committee evidence is pending.
-11. … the `committee_review` evidence block goes in the PR body.
+11. … obtain the verdict, put the `committee_review` evidence block in the PR body and check that G5 passes.
-13. Owner merge — the owner checks the committee sessions and squash-merges.
+13. Owner merge — the owner checks that every required check is green, the evidence is current and the committee sessions are valid, then squash-merges. The agent never merges.
```

The new note after the steps: "`/simplify` runs before the PR because any change after the reviewed head invalidates the evidence (step 12). It must not change behaviour, public interfaces or tests of ADR invariants, nor go beyond the plan."

**E4** — `STORY_WORKFLOW.md` lines 74–104 are plan §3.3.2 (plan lines 146–176), with one sentence changed (M1 of `e6e96e55`):

```diff
-The owner checks the inventory against `git diff --numstat <base> <head>` before merging.
+The owner checks the inventory against `git diff --numstat` run with exactly the bounds and exclusions of the identified diff below, before merging.
```

**E5** — `COMMITTEE_CONTEXT.md` v9:
- lines 111–112 are plan §3.3.3, identical (evidence sufficiency; simplicity as a review criterion);
- the version moves to 9 and S04 revision 2 is added as a source;
- the status reads: "Stories A1–A3 are merged (…), with **no application code**; the `qa` job is skipped visibly until Story B1…".

The removals:

```diff
-### Repository layout (target)   (13 lines: tree of api/, src/areopagus/ modules, tests/, deploy/, documentation/)
-It serves the current committee's main project and later projects and agents.
-**G3**: a PR on a `code` path (`src/`, `api/`, `deploy/`, workflows and actions, `documentation/adr/`, container files) references …
+**G3**: a PR on a `code` path (`policy.toml`) references …
-**G5**: a PR on a `sensitive` path (all of `src/areopagus/`, `tests/contract/`, `tests/security/`, `api/`, `deploy/`, `.github/`, `.devcontainer/`, `scripts/`, dependency manifests, governance control files, this file, container files) carries …
+**G5**: a PR on a `sensitive` path ("Gated paths" above; list in `policy.toml`) carries …
```

"Gated paths" in §1 still reads: "All of `src/areopagus/` and the control files are sensitive (G5)". Every dossier names the sensitive paths it touches ("Every dossier", "Sensitive paths").

**E6** — `committee-review/SKILL.md`, steps 1–3 and 7:

```diff
-1. Run `make obs-check`. …
-2. Check that `.governance.mk` exists … If not, stop: until A2, the owner runs the review from the governance checkout …
+1. Check that `.governance.mk` exists and sets `GOV_DIR` … If not, the automated review is unavailable: the owner runs a manual review (`GOVERNANCE_TOOLING.md`, interim steps) and gives you the session id and meeting number; continue at step 7.
+2. Run `make obs-check`. If it fails, stop and report.
 3. Check the dossier: …
+   Measure lines and estimated tokens as defined in "Size and evidence" …; above a soft limit the dossier must say why. For `pr_review`:
+   - the declared diff covers the review scope: PR base to reviewed content for an initial review, previously reviewed content to current reviewed content for a differential review; exclusions are explicit and justified;
+   - recompute the declared diff's SHA-256, and match the inventory against `git diff --numstat` with the same bounds and exclusions;
+   - the working tree is clean and the PR head is pushed. Pre-commit reviews identified by a git tree are run only through the manual review: before the evidence is recorded, the owner checks that the content commit has exactly the reviewed tree and that the next commit adds only the dossier.
+   Stop on any mismatch.
+7. … Update only the verdict, date, session, meeting and blockers; keep the owner's fields verbatim. A previous waiver is never valid for a revised dossier.
```

Unchanged: the evidence block format, the digest command, the "Never" list.

**E7** — `documentation/design/areopagus.md` §1 gets the old `CLAUDE.md` tree verbatim, after the line "Target module layout (moved from `CLAUDE.md` by `CVN-N017-EA-S04`); a module is created only in the Story that needs it". `CLAUDE.md` keeps a pointer to it, and the engine line with its node rules.

## 7. Question for the committee

1. Does the R1 mapping (§2, E2) show that no rule of the old "ADRs (summary)" and "Critical patterns" is lost?
2. Are the `COMMITTEE_CONTEXT.md` removals (E5), in particular the G3 and G5 path lists, restatements whose removal leaves the reviewers' criteria intact?
3. Do E3, E4 and E6 resolve the owner's documentary findings without changing a guardrail?
4. Does this dossier meet the policy it introduces: inventory matching `git diff --numstat`, identified diff, excerpts sufficient for each affected invariant?

---

## Verdict

**Verdict**: `REJECTED` · **Date**: 2026-12-23 · **Committee session**: `e9cc9082` · **Meeting**: not recorded

**Blockers**: B1 — the manual path of the committee-review skill (step 1, "continue at step 7") skips the dossier, diff, inventory and evidence checks of steps 3–4. M1 (minor): distinguish the reviewed content head from the evidence block's `reviewed_head_sha` in the template.

**Owner decision**: Manual session. Q1, Q2 (provided every dossier names its sensitive paths) and Q4 answered yes; Q3 partially, because of B1. No further size reduction requested. A differential revision 2 closes B1 and M1.

**Waiver**: None.
