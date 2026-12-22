# A0005 — Panels, prompts and contexts are private and live outside this repository; the API never returns them, and outputs are checked for disclosure

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New.

## Context

The committee's prompts and reference contexts are private assets (A0012 invariant 5).

## Decision

Scope: this ADR covers the bundle that the running service loads; the committee review context of this repository (`COMMITTEE_CONTEXT.md`) is public by construction and is not part of a bundle. Panels, prompts and contexts form a bundle built from a private repository, validated by the schema of this repository, and mounted read-only into the pod. This repository holds only the schema, one synthetic panel and one synthetic context under `tests/fixtures/bundle/`.

## Invariants

1. No real prompt, panel or context is committed *(process: owner review; fixtures are synthetic, A0009 invariant 4)*.
2. The server refuses to start if the bundle is missing or invalid, references a model not on the allowed list, or a model with no price entry (A0014 invariant 3).
3. `GET /v1/panels` and `GET /v1/contexts` return names, roles, models and versions only, never prompt or context text. Private prompts hold no secret *(process: review of the private bundle repository)*.
4. The bundle version is recorded in every review result.
5. The local copy used in development lives in the git-ignored `local/` folder.
6. Model outputs can quote their instructions, so outputs are scanned before they are stored or returned (A0015 invariant 10): each private prompt carries a canary string, and an output containing a canary or a long verbatim span of a prompt fails the review with `output_rejected`. Partial paraphrase cannot be detected and is a residual risk in `SECURITY.md`.

## Alternatives rejected

Prompts in this public repository (publishes private assets); prompts in a Kubernetes Secret edited by hand (unversioned, unreviewed).

## Consequences

Two repositories to keep in step; the schema is the contract between them.

## Rollback

Superseding ADR if the owner decides to publish the prompts.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
