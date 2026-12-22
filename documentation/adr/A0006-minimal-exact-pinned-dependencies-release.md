# A0006 — Minimal, exact-pinned dependencies; no release automation; Actions pinned by SHA

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New.

## Context

Supply-chain compromise of a dependency would expose a paid key and private dossiers. The LangChain stack brings a large, fast-moving tree of transitive dependencies.

## Decision

Exact versions in `pyproject.toml` and a committed, hash-locked `uv.lock`. Installs with `uv sync --locked`. No publishing workflow, third-party Actions pinned by SHA, base images pinned. The image is built by the owner outside this repository and pushed to a private registry.

## Invariants

1. Every dependency in `pyproject.toml`, runtime and development, is pinned with `==`.
2. `uv.lock` is committed with hashes, and CI fails when it is out of sync (`uv sync --locked`). The image installs from the lockfile only.
3. No workflow has `packages: write`, `id-token: write` or a publish or image-push step.
4. Every third-party `uses:` references a 40-character SHA.
5. A direct runtime dependency is a distribution that provides a module imported by `src/`, or the server process that runs it (`uvicorn`); the standard library and `areopagus` itself are excluded. The allowed runtime and development dependencies are listed in `policy.toml` only, not copied here; a change to either list needs an ADR in the same PR (G4). CI enforces them (`not_allowed`). From B1, an import check fails if `src/` imports a module whose distribution is not declared; `langchain_community` and `langgraph.prebuilt` are banned everywhere, and `langsmith` everywhere except `src/areopagus/observability/tracing_policy.py` (ruff banned-API with one per-file exception).
6. A PR that changes dependencies has a `## Dependencies` section (CI: G6) explaining why, including the changelog of every LangChain or LangGraph package it moves *(process: owner review of the content)*.
7. CI runs a vulnerability audit of the lockfile from Story B1.

## Alternatives rejected

Version ranges with automatic updates (silent drift); a workflow that publishes images (a release pipeline to protect).

## Consequences

Manual updates, more frequent with LangChain's release pace.

## Rollback

Superseding ADR stating the compensating control.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
