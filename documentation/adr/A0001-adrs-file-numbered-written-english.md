# A0001 — ADRs are per-file, numbered, and written in English

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New. Invariant 2 amended by `CVN-N017-EA-S03`: superseding applies to `active` ADRs; a `draft` ADR is amended in place with a History note; activation needs an explicit owner decision (owner decisions, 2026-12-23).

## Context

Decisions are taken in conversation and with an AI agent; reviews need a stable, citable statement of each decision and its rules.

## Decision

One Markdown file per decision in `documentation/adr/`, named `A<NNNN>-<kebab-slug>.md`, from `TEMPLATE_adr.md`, listed in `index.md`, in English.

## Invariants

1. Each ADR has an `Invariants` section. Each item is either a code or configuration invariant, checkable by reading the repository, or a process invariant marked *(process)*, which names its proof artefact: a CI check, a PR record (including the owner's review recorded on the PR), a runbook record or a dossier.
2. Numbers are never reused or renumbered. A changed decision of an `active` ADR is a new ADR that supersedes the old one. A `draft` ADR may be amended in place: its History line names the Story and the decision that amended it, and the index records the amendment. An ADR becomes `active` only by an owner decision recorded in its History line and in the index; merging a Story activates nothing *(process: owner review; deletions and renames are visible to `adr_index`)*.
3. The index lists exactly the ADR files (CI: `adr_index`), and a PR that changes an ADR also changes the index and `COMMITTEE_CONTEXT.md` (CI: G4).
4. ADRs are written in English *(process: owner review)*.
5. An ADR states decisions and invariants. Patterns, versions, parameters and file formats live in `policy.toml`, the design document or configuration, and the ADR refers to them instead of copying them *(process: owner review of each ADR change, G4)*.

## Alternatives rejected

One monolithic file (unbounded, noisy diffs); decisions in issues and PR threads (not versioned with the code).

## Consequences

Citable decisions; small writing cost.

## Rollback

Stop adding ADRs; existing files remain as a record.

*Note: CI's index check globs `documentation/adr/A[0-9]*.md`.*

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
