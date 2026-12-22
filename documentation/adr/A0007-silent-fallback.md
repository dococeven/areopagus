# A0007 — No silent fallback

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New.

## Decision

Invalid configuration, an invalid bundle, an invalid model output, an unexpected provider response, a model fallback not declared by the panel, or an interrupted review produces an explicit error or failure state, never a default.

## Invariants

1. Configuration and bundle are validated at start-up; a missing required value stops the process naming the variable, never its value.
2. Request bodies are validated against a strict schema; unknown fields are rejected (`extra="forbid"` on every Pydantic request model). Validation errors are returned as `application/problem+json` through replaced FastAPI error handlers, never as FastAPI's default `422` body.
3. An expert output that does not validate against its Pydantic schema marks that expert `failed` with a code; it is never repaired. `OutputFixingParser`, `RetryOutputParser` and any re-prompt with the validation error are not used.
4. A refusal, a truncated output or a provider error marks the attempt `failed`. No hidden retry or fallback: the SDK runs with `max_retries=0`; `with_retry`, `with_fallbacks`, LangGraph `RetryPolicy` (`retry_policy` on a node) and any provider parameter that lets the provider switch models (their names are listed in the design document) are not used; an AST check enforces all of them from B1. A retry or a fallback model, if the panel declares one, is a separate node of the graph behind its own gate and its own reservation (A0014 invariant 3, A0016 invariant 3), recorded in `models[].attempts` and `models[].fallback_used`.
5. Reviews found `running` or `queued` at start-up are marked `failed`, code `interrupted`, with their spent cost (zero for `queued`); they are not retried or resumed automatically, even from a LangGraph checkpoint (A0016).
6. No `except` swallows an error without emitting an event and re-raising or returning an error state. Ruff rules `BLE001` (blind except) and `S110` (`try`-`except`-`pass`) enforce the common cases from B1; other cases *(process: code review on the PR)*.

## Alternatives rejected

Best-effort defaults (hide misconfiguration); silent retry of failed experts (spends money and hides failures).

## Consequences

More explicit failure states.

## Rollback

Not applicable; individual optional defaults documented in the design doc.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
