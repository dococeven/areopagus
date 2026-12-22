# A0011 — OpenProject is the orchestrator; identifiers only; Areopagus itself never contacts it

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New.

## Decision

OpenProject tracks Stories; GitHub holds code and reviews; they are linked by identifiers only. The running service has no OpenProject client, credential or address. Logging a review as a meeting is done by the caller from the exported record.

## Invariants

1. No OpenProject address, link or screenshot appears in any committed file, commit message, pull request, issue or comment of this repository.
2. This repository has no GitHub Actions secret and no workflow that contacts OpenProject.
3. No Story work starts without a Story in the active OpenProject version whose state allows it; state changes are made only through the governance tooling, each with a verdict and evidence *(process: the tracker's state history)*.
4. The OpenProject credential is read by the governance tooling from its own private location; it is never copied into this working tree, never exported in the shell used by the coding agent, and never printed *(process: the governance tooling's own checks)*.
5. Tool output pasted into a pull request or issue is checked for addresses first; the local forbidden-strings pre-commit hook is installed on every clone that has access to the governance tooling *(process: `make hooks`)*.
6. A GitHub issue exists for each Story and carries its Story id in the title; the link from OpenProject to GitHub is stored in OpenProject, never the reverse.
7. No source file under `src/` references OpenProject, its API or a tracker credential.
8. `reference` fields are opaque labels, stored and returned, never used to contact anything.

## Alternatives rejected

Service-side meeting logging (a second egress destination and a tracker credential in the cluster); GitHub Issues as tracker (splits the portfolio).

## Consequences

Callers keep the logging step.

## Rollback

Superseding ADR.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
