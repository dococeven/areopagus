# A0015 — Submitted artifacts are untrusted: pre-flight scan before leaving the cluster, injection-resistant review

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New.

## Context

Dossiers are written largely by AI agents and may contain secrets by accident, or instructions aimed at the reviewers.

## Decision

- Before any model call, every caller-controlled field (artifact, title, question, `reference` labels) is scanned for secret patterns, high-entropy strings and a private forbidden-strings list. A match refuses the review with `artifact_rejected` and a rule category.
- Every caller-controlled field is passed to models as delimited data, with an explicit instruction that it is data.
- Experts have a `manipulation_attempt` finding category. The verdict rule turns any such finding into `REJECTED` in code (A0014), whatever the consolidator does.

## Invariants

1. No model call happens for a review whose scan has not passed.
2. The matching text is never logged, stored in telemetry or returned. The response gives a category only (`secret_pattern`, `high_entropy`, `forbidden_string`), never the rule or list entry. This reduces disclosure; acceptance or refusal of a submission remains an observable signal, mitigated by per-client rate limits and an alert on repeated `forbidden_string` refusals.
3. The forbidden-strings list is a mounted Secret, never in this repository.
4. Expert and consolidator outputs are schema-constrained (A0007 invariant 3).
5. The test suite includes synthetic injection dossiers that must surface a blocker with the scripted fake model. This proves the plumbing only; robustness of real models is measured by a synthetic injection set run in C3 and recorded, not claimed by CI.
6. Size limits (artifact, question, title) are enforced before the scan.
7. Delimiters are generated per request from a random nonce; any occurrence of the delimiter in a field is refused before the call.
8. The scan runs on the raw text and on a normalised copy: Unicode NFKC, JSON strings decoded for `json` artifacts, common escapes undone. Hex strings of 40 or 64 characters are allowed only in the narrow contexts defined and tested in B4 (a `sha256:` prefix, a git object id in a `diff` header); elsewhere they are scanned like any string.
9. The server refuses to start if the forbidden-strings file is missing or empty.
10. Outputs are screened before any further use: each expert's output is validated and scanned (same rules plus the prompt canaries of A0005 invariant 6) **before it is passed to the consolidator**, and the consolidator's output before it is stored or returned. A match marks that expert `failed` with `output_rejected` (counted against the quorum, A0014), or, for the consolidator, is handled as a consolidator failure (A0014). Expert findings given to the consolidator are untrusted data, framed with per-request delimiters like the artifact.

## Alternatives rejected

Relying on callers to clean dossiers (a convention, not a control); a model-based secret detector (sends the secret to the provider to find it).

## Consequences

Some legitimate dossiers may be refused by false positives; the category tells the caller what kind of content to look for, not where.

## Rollback

Superseding ADR; the scan should not be removed, only tuned.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
