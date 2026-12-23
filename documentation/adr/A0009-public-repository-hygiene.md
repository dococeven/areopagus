# A0009 — Public repository hygiene

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New.

## Decision

No secret, real host name, cluster name, registry, account identifier, key or personal identifier is ever committed. Secret scanning runs before each commit and in CI.

## Invariants

1. `.env`, `local/`, `secrets/` and database files are git-ignored; only `env.example` with fake values is committed (renamed from `.env.example` in A2, so that no `.env.*` file needs an exception).
2. Pre-commit runs secret detection with a committed baseline, private-key detection and the forbidden-strings hook.
3. Examples use `example.invalid`.
4. Test fixtures, including bundles and dossiers, are synthetic *(process: owner review; the forbidden-strings hook and `secrets_scan` catch known private values)*.
5. CI checks that no secret and no private file is tracked (`secrets_scan`, `private_files`), independently of local hooks.

## Alternatives rejected

A private repository (the owner chose public; hygiene is needed either way); relying on review alone (one missed commit is irreversible).

## Consequences

Deployment-specific files are created on the private side.

## Rollback

On a leak: rotate first, then rewrite history.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
