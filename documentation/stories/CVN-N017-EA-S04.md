# Story `CVN-N017-EA-S04` — Simplicity rules and review dossier size policy

**Epic**: `CVN-N017-EA` — Foundation · **wp**: `wp#290` · **Issue**: #12 · **State**: In progress

> Identifiers only (A0011): no tracker address or link. States and their criteria: `documentation/process/STORY_WORKFLOW.md`.

## Goal

Keep code, documents and review dossiers small. This Story adds explicit simplicity rules for every change, and a size and evidence policy for committee review dossiers.

## Scope

- **In: simplicity rules.**
  - A "Simplicity" section in `CLAUDE.md`.
  - `CLAUDE.md` shortened: the ADR summary and the critical patterns become one "Rules from the ADRs" section.
  - The 14 Story steps move to `documentation/process/STORY_WORKFLOW.md`, which becomes their only source, with `/simplify` before the PR (step 8).
  - Outdated status lines corrected (for example the "until A2" refusals).
- **In: review dossier size and evidence policy** (committee recommendation, A3 reviews `d380bc59` and `1dc167bf`).
  - Size targets per review type, with a soft limit in lines and an estimate in tokens.
  - No systematic full diff: critical excerpts, sufficient to assess every affected invariant.
  - Differential reviews by default from the second revision, inheriting accepted findings only for unchanged content.
  - `INCONCLUSIVE` when the evidence is insufficient.
  - Splitting a review that is too large.
  - The G5 binding of evidence to the reviewed revision and the dossier digest, unchanged.
- **In: where the rules apply.** The `pr_review` dossier template, the `/committee-review` skill, `COMMITTEE_CONTEXT.md`, and a B1 obligation in `CLAUDE_CODE_SESSIONS.md` (Ruff `C901`, `PLR0912`, `PLR0915`, thresholds in the B1 plan).
- **Out.**
  - Any application code (B1 and later).
  - Changes to guardrail scripts or G5 rules: G5 is kept as it is.
  - Activation of ADRs (owner decision, 2026-12-23: ADRs remain `draft`).

## Acceptance criteria

- [ ] `CLAUDE.md` has the "Simplicity" section and the merged rules section, carries no outdated status line, and keeps every rule of the current file (no ADR rule lost).
- [ ] `STORY_WORKFLOW.md` holds the 14 steps; `CLAUDE.md` refers to it and repeats only what must never be missed.
- [ ] The size and evidence policy is written once, in the process documentation, and applied in `TEMPLATE_pr_review_dossier.md` and the `/committee-review` skill.
- [ ] `COMMITTEE_CONTEXT.md` states the policy, so that a reviewer can return `INCONCLUSIVE` on insufficient evidence.
- [ ] The B1 obligation (Ruff complexity rules) is in `CLAUDE_CODE_SESSIONS.md`.
- [ ] `pre-commit run --all-files`, `make policy-render`, the hygiene checks and the script tests pass.
- [ ] The PR review dossier of this Story follows the new policy.

### Carried obligations

`documentation/process/CLAUDE_CODE_SESSIONS.md` lists none for this Story.

## Sensitive paths expected

Yes: `CLAUDE.md` and `documentation/process/COMMITTEE_CONTEXT.md` (`.claude/skills/` is not a sensitive path). A committee `pr_review` is required at PR time (G5).

## Records

| Item | Value |
|---|---|
| Branch | `docs/cvn-n017-ea-s04-simplicity-review-size` |
| Plan dossier | `documentation/reviews/<file>.md` |
| Plan review | session `<8 hex>` · `meeting#<n>` · verdict |
| PR | #<n> |
| PR review | session `<8 hex>` · `meeting#<n>` · verdict |
| Merged | YYYY-MM-DD (by the owner) |
