# Observability — Areopagus

Status: **no code yet.** This file is the reference that B1 and later Stories implement. Decisions: A0008 (structured logging, no content) and A0013 (fail-closed chain).

Chain: OpenTelemetry (Python API and SDK, OTLP exporter) → collector → Loki → Grafana. Service name `areopagus`. LangSmith and its OpenTelemetry integration are never used (A0016). Every event goes through the single `log_event(name, **fields)` helper, which emits an OpenTelemetry log record and mirrors `event=<name> key=value` on stdout.

## Events

| Event | When | Notable fields | Source |
|---|---|---|---|
| `server_started` | Start-up; the collector must accept it before the service admits anything | `build_sha`, version, `auth_mode`, panel and context versions | A0008 inv. 4, A0013 inv. 1 |
| `heartbeat` | Periodically; its absence for two intervals fires the owner's Grafana alert | `build_sha`, observability state | A0013 inv. 2a |
| `auth_refused` | Authentication or authorisation failed in the middleware | `code` (`unauthenticated`, `forbidden`), `request_id` | A0004 inv. 3 |
| `review_requested` | A review is admitted | `review_id`, `session_id`, `client_id`, `panel` | A0008 inv. 3 |
| `review_refused` | Refused before any model call (scan, budget, queue, observability) | `code` (e.g. `artifact_rejected`, `budget_exceeded`, `queue_full`, `observability_unavailable`) | A0008 inv. 3, A0015 |
| `review_started` | A worker claims the review | `review_id` | framing §8 |
| `expert_completed` | An expert node ends | `expert`, `model`, tokens, `cost_usd`, `outcome`, `code` on failure | framing §8 |
| `consolidation_completed` | The consolidator node ends | `model`, tokens, `cost_usd`, `outcome` | framing §8 |
| `review_completed` | Terminal: verdict computed | verdict, blocker count, `cost_usd`, `duration_ms` | A0008 inv. 3 |
| `review_failed` | Terminal: no verdict | `code` (e.g. `interrupted`, `output_rejected`, `store_unavailable`), spent cost | A0008 inv. 3 |
| `budget_exceeded` | A gate refuses a reservation | `review_id`, cap reached | framing §8, A0014 inv. 3 |
| `export_failed` | An OTLP export failed (also logged on stdout) | `code`, observability state | framing §8, A0013 inv. 2 |

Every review emits `review_requested` and exactly one terminal event (`review_completed`, `review_failed` or `review_refused`) with `review_id`, `client_id`, `duration_ms`, `outcome` and, on failure, `code` (A0008 invariant 3). Events that the ADRs require without fixing a name (client-file reload refused, A0004 inv. 5; store stop, A0017 inv. 7; retention purge counts, A0017 inv. 5; cancellation, A0014) are named in the design document (A3) and added here.

## Golden fields

`event`, `outcome`, `code`, `duration_ms`, `request_id`, `build_sha`, `auth_mode`, `client_id`, `review_id`, `session_id`, `panel`, `expert`, `model`, `input_tokens`, `output_tokens`, `cache_read_tokens`, `cost_usd` (A0013 invariant 6).

Errors carry a stable `code` and the exception's type name only (A0008 invariant 5).

## Never in telemetry

Never in any field, attribute, span, log record or stdout line (A0008 invariant 2):

- an API key, a client key or its hash, an `Authorization` header;
- the artifact or its title;
- the question;
- a prompt;
- findings text or consolidation text;
- `reference` values other than the project label.

Also never: exception messages, a validation error's `input`, a provider error body or a traceback (A0008 invariant 5). Secret-like attribute names are redacted by the emitter (A0013 invariant 7). The sentinel test (A0008 invariant 7) proves it.

## Observability states

Computed from the outcome of the service's own exports to the collector (A0013 invariant 2):

| Situation | State | Effect |
|---|---|---|
| Start-up, before the collector has accepted `server_started` | `UNAVAILABLE` | Nothing admitted |
| Last export accepted within the export interval | `HEALTHY` | Normal |
| Exports failing for less than the grace period | `DEGRADED` | Reviews admitted; events buffered in memory up to a bound; state on health |
| Exports failing beyond the grace period | `UNAVAILABLE` | `POST /v1/reviews` answers 503 `observability_unavailable`; no new model call; running reviews stop between calls; authenticated reads stay available |

Recovery to `HEALTHY` needs one accepted export.

## End-to-end proof

The service cannot see Loki (A0003 egress). The chain is proven outside it:

- **Deployment**: finished only when `server_started` with the deployed build SHA is found in Grafana (A0013 invariant 3).
- **Heartbeat alert** (planned in C1): a Grafana alert rule, as code in this folder, fires when no `heartbeat` has arrived for two intervals and notifies the owner, who can stop admissions by scaling to zero.

## Layout

- `dashboards/` — Grafana dashboards as JSON, with no address (A0013 invariant 8): reviews per day and per client, verdict ratio, cost per review and per day against caps, p50/p95 duration, refusals by code, auth failures.
- `dev/` — local development configuration (no real endpoint).
