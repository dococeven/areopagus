# A0013 — Full observability chain, fail-closed; no new model call while the export path is unavailable

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New. Revised in revision 6.

## Decision

OpenTelemetry → collector → Loki → Grafana, a precondition at start-up, at runtime, at deployment and in skills. Service name `areopagus`.

## Invariants

1. Start-up refuses without OTLP export configured, or if `server_started` is not accepted by the collector within the timeout.
2. The service knows only what it can observe within A0003's egress: the outcome of its own exports to the collector. Three states, reported by health:

   | Situation | State |
   |---|---|
   | Start-up, before the collector has accepted `server_started` | `UNAVAILABLE` |
   | Last export accepted within the export interval | `HEALTHY` |
   | Exports failing for less than the grace period | `DEGRADED` |
   | Exports failing beyond the grace period | `UNAVAILABLE` |

   `HEALTHY` and `DEGRADED` admit new reviews; in `DEGRADED`, events are buffered in memory up to a bound and the state is visible on health. In `UNAVAILABLE`, `POST /v1/reviews` answers 503 `observability_unavailable`, no new model call starts, running reviews stop between calls with that code and their spent cost, and authenticated reads stay available, logged on stdout by `log_event`. Recovery to `HEALTHY` needs one accepted export.
2a. End-to-end proof (collector → Loki → Grafana) is not observed by the service, which has no route to Loki. It is checked outside it: at deployment (invariant 3) and continuously by a Grafana alert on the absence of the service's periodic `heartbeat` event for two intervals, which notifies the owner *(process: alert rule as code in `observability/`, C1)*. The owner can then stop admissions by scaling to zero.
3. A deployment is finished only when `server_started` with the deployed build SHA is found in Grafana *(process: the runbook's deployment record)*.
4. Every governance skill starts with `make obs-check`.
5. Python OpenTelemetry API and SDK, and standard `OTEL_*` configuration only; LangSmith's OpenTelemetry integration is not used.
6. Golden fields: `event`, `outcome`, `code`, `duration_ms`, `request_id`, `build_sha`, `auth_mode`, `client_id`, `review_id`, `session_id`, `panel`, `expert`, `model`, `input_tokens`, `output_tokens`, `cache_read_tokens`, `cost_usd`.
7. No content in attributes (A0008); secret-like attribute names are redacted by the emitter.
8. Dashboards are JSON under `observability/dashboards/`, with no address.
9. Collector address and credentials are runtime configuration only; credentials are read from a mounted file, never from an `OTEL_*_HEADERS` variable.
10. Tests use the in-memory exporter; it is the only context without the chain.

## Alternatives rejected

Best-effort telemetry (a broken chain hides spend and abuse); stdout scraping (no start-up guarantee).

## Consequences

An export outage beyond the grace period stops new reviews. A break between the collector and Loki does not stop the service; it is caught by the heartbeat alert and the owner.

## Rollback

Relax invariant 2 to a warning through a superseding ADR; invariants 1 and 3 stay.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
