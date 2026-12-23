# A0008 — Structured logging; no artifact, question, prompt or finding content anywhere in telemetry

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New. Invariant 3 amended by `CVN-N017-EA-S03`: `review_cancelled` added to the terminal events (owner decision, plan of A3, Q3).

## Decision

One `log_event(name, **fields)` helper emits OpenTelemetry log records (A0013) and mirrors `event=<name> key=value` on stdout. No `print` and no direct `logging` call in `src/` outside it. LangGraph and LangChain events reach telemetry only through a callback handler of this repository that calls the helper.

## Invariants

1. No `print` and no `logging` call in `src/` outside the helper (lint rule). The content-dropping handler is installed on the **root logger**, so every library logger, whatever its name, keeps only the logger name, the level and the exception type: no message, arguments or traceback. Uvicorn runs with that logging configuration and without access logs.
2. The following are never in a field: an API key, a client key or its hash, an `Authorization` header, the artifact, its title, the question, a prompt, findings text, consolidation text, or `reference` values other than the project label.
3. Every review emits `review_requested` and a terminal event (`review_completed`, `review_failed`, `review_cancelled`, `review_refused`) with `review_id`, `client_id`, `duration_ms`, `outcome` and, on failure, `code`.
4. Start-up emits `server_started` with build SHA, version, auth mode, panel and context versions.
5. Error events, `problem+json` bodies, span attributes and failure records carry a stable `code` and the exception's type name only, never its message, a validation error's `input`, a provider error body or a traceback. Spans are created only through one helper of this repository, which passes `record_exception=False` and `set_status_on_exception=False` and sets the status description to the code, because OpenTelemetry's span context managers record exceptions by default (B1 verifies the defaults for the pinned version).
6. Channels outside `logging` are closed at start-up: `logging.captureWarnings(True)`; `sys.excepthook`, `threading.excepthook`, `sys.unraisablehook` and the event loop's exception handler route to `log_event` with the type only; `logging.lastResort` is replaced. A failure before this configuration is in place exits with a fixed message and no traceback.
7. The sentinel test injects a sentinel string into every caller-controlled field (artifact, title, question, `reference`, the `Authorization` header) and into the fake provider's error bodies and outputs, then forces each failure path listed in the design document. It asserts that the sentinel appears nowhere in the in-memory exporter, captured stdout and stderr, response bodies, or the failure fields of stored records (content tables hold content by design, A0017).

## Alternatives rejected

Free-form messages and exception text (leak-prone: Pydantic, parser and provider errors can quote the input); a general logging library (redundant with OpenTelemetry); LangSmith as the tracing tool (sends content to a third party, A0016).

## Consequences

Debugging content issues needs the fake model server, not logs.

## Rollback

Not applicable.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
