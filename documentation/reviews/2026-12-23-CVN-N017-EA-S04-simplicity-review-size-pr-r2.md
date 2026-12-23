# PR review — `CVN-N017-EA-S04` — PR #13 — revision 2 (differential)

**Story**: `CVN-N017-EA-S04` · **PR**: #13 · **Plan**: `documentation/reviews/2026-12-23-CVN-N017-EA-S04-simplicity-review-size-plan.md` · **Date**: 2026-12-23 · **Revision**: 2 · **Size**: 108 lines, ~2,090 tokens
**Reviewed base**: `262e9973f34482b6b4689ce27264e064b44b2c81` (the PR's base) · **Previously reviewed**: content head `cd7e57d16ac5fb14f29dde592e6140f4823ac41e`, dossier `…-simplicity-review-size-pr.md` (digest `e239e983…`), session `e9cc9082`, `REJECTED` · **Reviewed content head**: `c19fdacff378cedecc3be8cb1d6522e5a7f5d54f`, tree `2725895329f35d00766d7f45f317c3a64cda5cb4`

> Self-contained and public (A0012 invariant 4). Differential review ("Size and evidence" in `STORY_WORKFLOW.md`). The text above `## Verdict` is digested into the `committee_review` evidence block. The commit that adds this dossier follows the reviewed content head, with no other change, and is the evidence block's `reviewed_head_sha`.

## 1. Findings of `e9cc9082` and their treatment

| Finding | Treatment | Evidence |
|---|---|---|
| B1: the manual path of the skill jumps from step 1 to step 7 and skips the checks of steps 3–4 | The manual mode now applies the same dossier, diff, inventory and evidence checks. For a pre-commit review it checks the reviewed tree and establishes the final reviewed head before evidence is written. Only then does it take the verdict and session from the owner | E1 |
| M1: distinguish the reviewed content from the evidence block's `reviewed_head_sha` | The template header names the reviewed content (commit or tree) and states that the next commit, which adds only the dossier, is the `reviewed_head_sha` | E2 |

The CodeRabbit round on `cd7e57d` left four comments, each answered on the PR:

| Comment | Treatment | Evidence |
|---|---|---|
| Skill step 1: the manual fallback writes evidence without checks | Fixed, as B1 above | E1 |
| Skill step 7: keeping the owner's fields verbatim carries a stale waiver into a revised dossier, and G3 would accept it | Fixed in the skill: a stale waiver stops it until the owner clears or renews the line; the agent never edits it. Binding waivers to a digest in G3 is escalated to the owner: guardrails are out of scope (plan §1) | E3 |
| `COMMITTEE_CONTEXT.md`: the G3 and G5 path lists were removed | Answered, no change: plan §3.3.4 and Q2 of `e9cc9082` (dossiers name their sensitive paths; the owner checks the classification) | — |
| Template: the diff digest must exclude the dossier | Fixed: the diff runs to the reviewed content, and the next commit adds the dossier | E2 |

The second round, on `d132922`, left one comment:

| Comment | Treatment | Evidence |
|---|---|---|
| The manual mode skipped `make obs-check`, which is no longer the first step | Fixed in `ac595fc`. `make obs-check` is the first step again. A refusal for absent wiring leads to the manual mode, and any other failure stops. Checking the wiring before the probe, as the skill review asked (M2), is kept as the refusal reasons | E1 |

The third round, on `ac595fc`, left one comment. Step 2 could send a tree-identified pre-commit review to the automated mode, against step 3. It is fixed in `c19fdac`: the automated mode now excludes such reviews (E1).

The verdict block of the revision 1 dossier is written. Its digest is unchanged: `e239e983b21274b90b8a7375fff945fb6e19f6004956e0f841667532b2bdb701`.

## 2. Changes since the previous review

**Diff**: `git diff cd7e57d c19fdac`, with no exclusion. The SHA-256 of its output is `47919e457da781427fad07eb9935803aeb7ab4a358d32fae7d378a3dce56f555`.

| File | +/− | Risk | Evidence |
|---|---|---|---|
| `.claude/skills/committee-review/SKILL.md` | +3/−3 | control | E1, E3. **Removed**: the direct jump to step 7 without checks |
| `documentation/templates/TEMPLATE_pr_review_dossier.md` | +2/−2 | low | E2 |
| `documentation/reviews/…-simplicity-review-size-pr.md` | +244/−0 | low | The revision 1 dossier, reviewed in `e9cc9082`, with its verdict block |

**Maintenance delta**: `production +0/−0 | tests +0/−0 | docs +249/−5 (without the revision 1 dossier: +5/−5) | files +1/−0 | dependencies +0/−0`.

No sensitive path changed since `cd7e57d`. The PR's sensitive paths are still `CLAUDE.md` and `COMMITTEE_CONTEXT.md`, unchanged since revision 1.

## 3. Non-regression evidence

- Every file other than the three above is byte-identical to `cd7e57d`. `git diff --numstat cd7e57d c19fdac` lists exactly the three rows of §2.
- The conclusions of `e9cc9082` on unchanged content are inherited. They cover the Simplicity section, the R1 mapping, the 14 steps and G5 sequencing, the inventory bounds, the A3 references, meeting logging, the tree-bound reviews in the documentation, the owner's fields and no net growth of the permanent context.
- `pre-commit run --all-files` passes on `c19fdac`, and so do the 114 script tests.
- `committee-review/SKILL.md` stays at 72 lines and the template at 66. The before/after table of revision 1 is otherwise unchanged.
- This dossier: 108 lines and about 2,090 tokens, within the differential target (100–250 lines, 4,000 tokens).

## 4. Excerpts

**E1** — `.claude/skills/committee-review/SKILL.md`, steps 1–2:

```diff
-1. Check that `.governance.mk` exists and sets `GOV_DIR` (do not print its value). If not, the automated review is unavailable: the owner runs a manual review (`documentation/process/GOVERNANCE_TOOLING.md`, interim steps) and gives you the session id and meeting number; continue at step 7.
-2. Run `make obs-check`. If it fails, stop and report.
+1. Run `make obs-check` first. If it fails, stop and report, unless it refuses because the wiring is absent (`event=gov_refused` with `reason=no_governance_mk`, `governance_dir_missing` or `capability_not_configured`): then the automated review is unavailable, and you continue in manual mode (step 2).
+2. Choose the mode. Automated: the check passed, `.governance.mk` sets `GOV_DIR` and the committee command (do not print their values), and the review is not a pre-commit review identified by a git tree. Otherwise manual (`documentation/process/GOVERNANCE_TOOLING.md`, interim steps): apply the dossier, diff, inventory and evidence checks of steps 3–4; for a pre-commit review, check the reviewed tree and establish the final reviewed head before writing evidence. Obtain the verdict, session id, meeting number and blockers from the owner, then continue at step 7.
```

The refusal reasons are those of `scripts/gov.sh`, which is unchanged.

Steps 3–4, as reviewed in revision 1 (E6), check the following:
- the diff scope, including exclusions;
- the recomputed diff SHA-256;
- the inventory against `git diff --numstat` with the same bounds;
- the tree equality for pre-commit reviews;
- `reviewed_base_sha`, `reviewed_head_sha` and `dossier_sha256`.

**E2** — `documentation/templates/TEMPLATE_pr_review_dossier.md`, lines 4 and 50:

```diff
-**Reviewed base**: `<40 hex>` · **Reviewed head**: `<40 hex>` (the PR head commit, not the synthetic merge commit)
+**Reviewed base**: `<40 hex>` · **Reviewed content**: commit `<40 hex>` or tree `<40 hex>`. The next commit adds this dossier with no other change; it is the evidence block's `reviewed_head_sha` (the PR head commit, not the synthetic merge commit)
-Full diff: `git diff <base> <head>`, SHA-256 of its output `<64 hex>`.
+Full diff: `git diff <base> <reviewed content>`, SHA-256 of its output `<64 hex>`. This dossier is not in it: the next commit adds it.
```

**E3** — `.claude/skills/committee-review/SKILL.md`, step 7:

```diff
-   … keep the owner's fields verbatim. A previous waiver is never valid for a revised dossier.
+   … keep the owner's decision verbatim. A previous waiver is never valid for a revised dossier: if the dossier changed since a `**Waiver**:` line was written, stop and ask the owner to clear or renew it before you write the verdict.
```

## 5. Question for the committee

1. Does E1 close B1: does the manual mode now run `make obs-check` and apply the checks of steps 3–4 before any evidence is written?
2. Does E2 close M1?
3. Do E2 and E3, and the answer on the path lists, settle the CodeRabbit comments within the plan's scope?

---

## Verdict

**Verdict**: `PASSED` · **Date**: 2026-12-23
**Committee session**: `e6763dfa`
**Meeting**: None

**Blockers**: None.

**Owner decision**:

**Waiver**:
