# A0012 — Committee reviews apply to this repository too; until Areopagus v1 is live, through the existing governance tooling

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New.

## Decision

Plan dossiers are reviewed before implementation, and PRs on sensitive paths before merge. Until Epic D switches the tooling to Areopagus, reviews run through the private governance tooling with an `areopagus` context. The committee is advisory; the owner decides.

## Invariants

1. Every plan dossier ends with a verdict block: `PASSED`, `REJECTED` or `INCONCLUSIVE`, date, 8-hex session id, meeting number, blockers, owner's decision, and an optional waiver line in the format of guardrail G3.
2. `REJECTED` and `INCONCLUSIVE` block the next step until a re-run gives `PASSED` or the owner writes a waiver in the dossier. G3 enforces it on PRs. The owner's break-glass merge is the only exception to this invariant and to invariant 3, recorded as in A0010 invariant 1.
3. A PR that changes a `sensitive` path of `.github/guardrails/policy.toml` carries a `committee_review` evidence block for a `pr_review` session, bound to the Story and to the reviewed commit; a code change after that commit invalidates it (CI: G5). That the session exists and covers that diff is checked by the owner before merging until Epic D, then automatically *(process: owner merge)*.
4. Dossiers are self-contained and public: nothing that may not be sent to an external model provider.
5. Session records, prompts and retrieved knowledge are never committed.
6. Each session is logged as a meeting linked to the Story before the Story changes state *(process: the meeting number in the verdict block)*.
7. Areopagus never reviews a PR that changes its own verdict rule or graph (`src/areopagus/engine/`) or its bundle schema with a bundle built from that same PR: such reviews run against the deployed version.

## Alternatives rejected

Owner-only review (no second perspective); waiting for Areopagus v1 before any review (no review of the foundations).

## Consequences

Dependence on the private tooling until Epic D.

## Rollback

Superseding ADR.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
