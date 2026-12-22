# A0010 — Story-driven process with gated reviews

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New.

## Decision

Stories through the eight states of `STORY_WORKFLOW.md`; a plan dossier reviewed before implementation; every change through a PR, squash-merged by the owner.

## Invariants

1. No commit on `main` other than squash merges of pull requests, except the owner's initial commit of an empty repository. The owner's break-glass merge (plan of A1, §3.3) is the only exception to invariant 3, and is followed by a recorded `chore(break-glass)` PR.
2. PR title is a conventional commit and references a Story id unless labelled `docs`, `chore` or `trivial`.
3. A PR that changes a `code` path of `.github/guardrails/policy.toml` references a plan dossier of the same Story whose verdict line is `PASSED`, or `REJECTED` or `INCONCLUSIVE` with the owner's waiver (CI: G3).
4. One Story `In progress` at a time *(process: the tracker's state history)*.
5. The agent never merges and never pushes to `main`.

## Alternatives rejected

Direct commits for small changes (hide changes from review); a lighter process (one process for all of the owner's projects).

## Consequences

Overhead on trivial changes, mitigated by label exemptions.

## Rollback

Lighten gates through a superseding ADR; the PR-only rule stays.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
