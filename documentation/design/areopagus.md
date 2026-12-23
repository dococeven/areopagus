# Areopagus — design document

**Status**: written by Story `CVN-N017-EA-S03` (plan `documentation/reviews/2026-12-23-CVN-N017-EA-S03-design-api-contract-plan.md`, verdict `PASSED`, session `e1075af4`). No code implements it yet; Epic B does.

This document holds the patterns, versions, parameters and names that the ADRs leave open (A1 plan §11, O-5.2). The ADRs in `documentation/adr/` hold the decisions; where this document and an ADR disagree, the ADR prevails and this document is corrected. The contracts are:

- `api/openapi.yaml`: the HTTP contract (OpenAPI 3.1.2);
- `api/schemas/bundle.schema.json`: the bundle manifest (JSON Schema 2020-12);
- `api/schemas/model-catalogue.schema.json`: the approved model catalogue (JSON Schema 2020-12).

Paths and guardrail rules live only in `.github/guardrails/policy.toml`.

## 1. Overview

```text
client ──HTTPS──▶ ingress ──▶ FastAPI on uvicorn (one pod, one replica)
                                 │ global middleware: authentication, scope, rate limit
                                 │ routes: validation, idempotency, admission
                                 ▼
                     SQLite (admission queue, reviews, spend ledger, outbox)
                                 ▲
                                 │ worker: one LangGraph run per review
                                 ▼
gate → expert × N (Send) → screen → gate → consolidate → screen → verdict → record
                                 │
                     ChatAnthropic → egress transport (request check, dispatch intent) → model API
```

Telemetry goes only through `log_event` to the OTLP collector (A0008, A0013). Nothing else leaves the pod.

Target module layout (moved from `CLAUDE.md` by `CVN-N017-EA-S04`); a module is created only in the Story that needs it:

```text
api/openapi.yaml                 the contract, written by hand (A3)
pyproject.toml, uv.lock          exact pins (B1)
src/areopagus/
├── server/        HTTP entry point (FastAPI on uvicorn), routing, problem+json
├── auth/          client keys, scopes, rate limits (global middleware)
├── config/        fail-fast configuration, refusal of LANGSMITH_/LANGCHAIN_/LANGGRAPH_/ANTHROPIC_ variables
├── observability/ OpenTelemetry, log_event, export gate, callback handler, tracing_policy.py
├── egress/        allowed-host httpx transport for the model client
├── model/         ChatAnthropic construction (the only importer of langchain_anthropic / anthropic)
├── engine/        the LangGraph graph, gates, screens, verdict rule, budgets
├── bundle/        bundle schema, loading, validation
├── scan/          pre-flight scan
└── store/         SQLite: reviews, admission queue, spend ledger, idempotency
tests/  tests/fixtures/bundle/   synthetic panel and context only
deploy/chart/                    generic Helm chart (C1)
observability/                   event table, dashboards as code
documentation/                   adr, design, process, reviews, runbooks, templates, epics, stories
```

## 2. HTTP layer

### 2.1 FastAPI conditions (framing §4.1)

| Condition | Pattern | Checked by |
|---|---|---|
| No generated contract or docs | `FastAPI(openapi_url=None, docs_url=None, redoc_url=None)`; `/openapi.json`, `/docs`, `/redoc` answer `404 not_found` | Contract test (B1) |
| Every error is `problem+json` | Handlers registered for `RequestValidationError` and Starlette's `HTTPException`, plus a catch-all for `Exception`; each builds the `Problem` of the contract | Contract test (B1) |
| Unknown fields refused | Every Pydantic request model has `model_config = ConfigDict(extra="forbid")` | Unit and contract tests (B1) |
| Authentication before routing | One pure ASGI middleware, outermost, enforcing steps 1–4 of §2.3; it writes its own `problem+json` responses because it runs before FastAPI's exception handlers | Contract test (B1); stop rule in the plan (§2) if a middleware does not run for unknown paths |
| Responses tested against the contract | Contract tests validate every response of the running server against `api/openapi.yaml` | Contract tests (B1–B5) |

A validation error is translated to `400 invalid_request` with a `reason` (`unknown_field`, `wrong_type`, `missing_field`, `invalid_value`) and, for a declared property only, a `field` JSON Pointer built from the model, never from the error's `loc` or `input`. Pydantic errors quote the input (`input_value`), so nothing of the error object reaches the response or the telemetry except its type name (A0008 invariant 5).

### 2.2 Authentication and scopes

- Header `Authorization: Bearer areo_<client>_<secret>`. A malformed key is refused before hashing. The SHA-256 of the full key is compared in constant time with the stored hashes (A0004).
- A `401` carries `WWW-Authenticate: Bearer realm="areopagus"`, without error description.
- Scopes: `reviews:create` (create, estimate), `reviews:read` (own reviews), `reviews:read_all` (every read of `reviews:read`, on every client's reviews; no create, no cancel), `reviews:cancel` (own reviews only), `catalog:read` (panels, contexts).
- A review of another client, for a client without `reviews:read_all`, is `404 not_found`.

### 2.3 Order of checks

On `POST /v1/reviews`, the first failure answers:

1. Authentication (`401 unauthenticated`).
2. Route and method (`404 not_found`, `405 method_not_allowed` with `Allow`).
3. Scope (`403 forbidden`).
4. Rate limit (`429 rate_limited`, `Retry-After`).
5. Media type (`415 unsupported_media_type`).
6. Body size: 300 KiB (`413 payload_too_large`).
7. `Idempotency-Key` presence and form (`400 idempotency_key_missing`, `idempotency_key_invalid`).
8. Structural validation against the contract only, independent of the bundle and the catalogue: schema, field limits, no duplicate in `experts` (`400`, `413`); then canonicalisation of the body.
9. Idempotency lookup: replay `200`, or `409 idempotency_conflict`.
10. Validation against mutable configuration: panel, context, `type` in the panel's review types, expert selection (`400 invalid_request`, `400 invalid_expert_selection`).
11. Observability state (`503 observability_unavailable`).
12. Spend state (`503 spend_reconciliation_required`).
13. Pre-flight scan (`422 artifact_rejected` with `category`).
14. Estimate against the four caps (`422 request_budget_exceeded`, `422 panel_budget_exceeded`, `429 client_budget_exceeded`, `503 service_budget_exceeded`).
15. Atomic admission, one `BEGIN IMMEDIATE` transaction: the key is checked again first (a concurrent identical request committed meanwhile gives the replay `200`; a different body gives `409`), then capacity (`503 queue_full`), then the key insert and the review creation (A0017 invariant 4).
16. `202`, then the worker is notified.

The idempotency lookup comes after structural validation and canonicalisation, and before any validation against mutable panel, context, bundle or catalogue configuration. A replay of an admitted request is independent of later configuration changes. Other endpoints apply the steps among 1–8 and 10 that concern them. Steps 1–4 run in the middleware. Step 2 comes after step 1 on purpose: an unauthenticated caller learns nothing about which paths exist.

### 2.4 Headers

| Header | Where |
|---|---|
| `Cache-Control: no-store` | Every `/v1/*` response |
| `X-Request-Id` | Every response; equal to the problem's `request_id` |
| `Location: /v1/reviews/{review_id}` | `202` and replay `200` of `POST /v1/reviews` |
| `Retry-After` (seconds) | `429` and `503` when the delay is known; for daily caps, the seconds to the next UTC midnight |
| `WWW-Authenticate` | Every `401` |
| `Allow` | Every `405` |
| `Content-Type: application/problem+json` | Every error |

### 2.5 Errors

The codes, statuses and members are in the `Problem` schema of the contract. `type` is `https://example.invalid/problems/<code>`, an identifier, not a link to fetch. There is no `detail` member. `field` is a JSON Pointer to a property declared by the contract, built from the schema; an unknown property gives `reason: unknown_field` without `field`, because a property name is caller-controlled. There is no `402`: RFC 9110 reserves it.

### 2.6 Pagination

Keyset on (`created_at` descending, `review_id`). The cursor is opaque (an authenticated, encoded position), bound to the client and the filters, valid for 24 hours. A cursor reused with other filters, by another client, or after expiry is `400 invalid_cursor`. A new review never shifts a page already served. `limit` 1–100, default 20; `next_cursor` is absent on the last page.

## 3. Requests

### 3.1 Body and limits

As `ReviewRequest` in the contract. Limits (framing H2, A0015 invariant 6), checked before the scan: artifact content ≤ 256 KiB in UTF-8 bytes, question ≤ 8 KiB in bytes, title ≤ 200 characters, body ≤ 300 KiB. A `json` artifact must parse; it is then passed to the models as delimited data like any format.

### 3.2 Expert selection

1. A selection only narrows the set of experts that run. It never changes the panel's quorum, its mandatory experts or its verdict rule; the verdict rule reads the panel's values.
2. A valid selection has no duplicate id, names only experts of the panel, includes every mandatory expert, and has at least the panel's quorum of experts.
3. With `quorum: "all"`, the only valid selection is the whole panel. Omitting `experts` selects the whole panel.
4. An invalid selection is `400 invalid_expert_selection` with `reason` (`duplicate`, `unknown_expert`, `mandatory_missing`, `below_quorum`), never the id. Duplicates are found at step 8 (schema `uniqueItems`); the other rules at step 10.
5. The consolidator is not caller-selectable. It runs whenever the review reaches the consolidation stage and its gate passes; it does not run when no expert succeeded, after a cancel, or when a gate refuses.
6. The result and the export record the selection (`experts_used`).

### 3.3 Idempotency

| Situation | Response |
|---|---|
| New key | Admission; `202 ReviewAccepted`, `Location` |
| Same key, same canonical body, any status | `200 ReviewAccepted` with the current status, `Location`; no new reservation or run; event `idempotency_replayed` |
| Same key, different canonical body | `409 idempotency_conflict`; event `idempotency_conflict` |
| Request refused before admission | The key stays unused |
| Two identical submissions at once | One review; the other gets the replay `200` (step 15) |
| Panel, context, bundle or catalogue changed or removed since admission | The replay returns the existing review, bound to the versions recorded at admission |

The key is scoped to the client. Canonical body: JSON with keys sorted, no insignificant whitespace, UTF-8. The key expires 24 hours after its review reaches a final status (A0017 invariant 4). The draft `draft-ietf-httpapi-idempotency-key-header-09` suggests `422` for a key reused with another payload; Areopagus answers `409`, as A0017 decides (plan Q2).

Acceptance (B5): a replay after the panel was removed from the bundle and the catalogue changed returns the existing review, with no new admission, reservation or model call.

### 3.4 Estimates

`POST /v1/estimates` takes the review body, applies steps 1–6, 8 and 10 (no `Idempotency-Key`: an estimate creates nothing), and computes `low_usd` (every expert and the consolidator at the input bound only, no output) and `high_usd` (the worst case the gates would reserve: input bound plus `max_tokens` at the highest applicable price, for every node including declared fallbacks). The response returns, for each node and model, the `input_tokens_bound` used (`Estimate.input_bounds`, at least one entry). Test (B1): the entries cover exactly every node and model pair of the estimate, declared fallbacks included. No review, no reservation, no scan, no model call, no provider token counting (plan D4).

## 4. Review lifecycle

### 4.1 States

`status`: `queued → running → completed | failed | cancelled`, and `queued → failed | cancelled` (A0014). A refused request creates no review (plan D2).

| `status` | `verdict` | `failure` | `cancel_requested` | `cancellation_reason` |
|---|---|---|---|---|
| `queued` | forbidden | forbidden | `false` | forbidden |
| `running` | forbidden | forbidden | `true` or `false` | forbidden |
| `completed` | required | forbidden | absent | forbidden |
| `failed` | forbidden | required | absent | forbidden |
| `cancelled` | forbidden | forbidden | absent | required, `client_request` |

The same constraints apply to `Review` and `ReviewSummary`, which both carry `cancellation_reason`. Code enums (contract): `ReviewFailureCode`, `ExpertFailureCode`, `AttemptOutcome`, `CancellationReason`. A cancelled review has no `failure`; a call in flight at the cancel keeps its own `AttemptOutcome`.

### 4.2 Cancellation

| State when `:cancel` arrives | Effect | HTTP |
|---|---|---|
| `queued` | Conditional update to `cancelled`; terminal event `review_cancelled` | `200` (`cancelled`) |
| `running` | `cancel_requested` set; the run stops at the next node boundary; event `review_cancel_requested` | `202` (`running`, `cancel_requested: true`) |
| `running`, already requested | No change | `202` |
| `cancelled`, `completed`, `failed` | No change | `200` with the final status (A0014) |
| Another client's review, or absent | — | `404 not_found` |

- A cancel of a `queued` review is one conditional update `… SET status = 'cancelled' WHERE review_id = ? AND status = 'queued'`. If it changes no row, the worker claimed the review meanwhile (its claim is `… SET status = 'running' WHERE status = 'queued'`): the handler follows the `running` path, `… SET cancel_requested = 1 WHERE review_id = ? AND status = 'running'`, and answers `202`; if that changes no row either, the review is final and the handler answers `200` with it.
- Every reservation transaction of the gate requires `status = 'running' AND cancel_requested = 0` on the review row; otherwise no reservation is made and the run stops.
- The final status of a running review is written by one conditional update (`… WHERE status = 'running'`). The first committed final status wins, cancel or completion; only the winner writes the terminal event to the outbox, with the cost of every attempt of the review.
- A cancel never starts a model call: the gate checks `cancel_requested` before every reservation, and the dispatch intent checks it again in the same update that authorises the send (§7.3).
- A cancel never releases a reservation in `DISPATCH_INTENT`. A call in flight is waited for up to its timeout; its row becomes `SETTLED` or `UNKNOWN`, and its cost is part of the cancelled review's cost.
- A cancel never overwrites a final result.

### 4.3 Terminal events: outbox

The conditional update guarantees one terminal state. Delivery of the terminal event is guaranteed at least once by an outbox in SQLite:

1. The finalisation transaction inserts the terminal event (`review_completed`, `review_failed`, `review_cancelled`) in table `outbox` with `event_id` = `<review_id>:<event name>`, in the same transaction as the final status.
2. The emitter exports it; when the collector accepts the export, the row is marked delivered.
3. At start-up and every export interval, undelivered rows are exported again.
4. The event carries `event_id`; dashboards and consumers count distinct `event_id`.

`review_refused` has no stored review and is emitted directly. Non-terminal events use A0013's in-memory buffering and can be lost in a crash: a recorded residual.

Tests (B3): a crash after the final commit and before the export finds the event exported once at restart; a crash after the collector accepted the event and before the delivered mark was persisted re-exports it at restart with the same `event_id`, and the dashboard query counts one logical event.

### 4.4 Start-up recovery

`queued` and `running` reviews become `failed`, code `interrupted`, with their charged cost (A0007 invariant 5). Ledger recovery follows A0017 invariant 2. Undelivered outbox rows are exported. The spend state is read from the store.

## 5. Verdict

The rule `a0014@1` (A0014) runs in the `verdict` node, which makes no model call. Decision table, one table-driven test per row (B3):

| Test id | Situation | Result |
|---|---|---|
| V01 | No expert succeeds | `failed` `no_expert_succeeded`, no verdict |
| V02 | Consolidator fails, an established blocker or `manipulation_attempt` exists | `REJECTED` |
| V03 | Consolidator fails, no blocker and no `manipulation_attempt` | `failed` `consolidator_failed`, no verdict |
| V04 | An expert reports `manipulation_attempt` | `REJECTED` |
| V05 | An established blocker covered by a lower-severity item, not dismissed | `REJECTED` |
| V06 | An established blocker both covered and dismissed | `REJECTED` |
| V07 | An established blocker validly dismissed, no other blocker | `INCONCLUSIVE` |
| V08 | Quorum not reached, an established blocker | `REJECTED` |
| V09 | Quorum not reached, no blocker | `INCONCLUSIVE` |
| V10 | A mandatory expert failed, no blocker | `INCONCLUSIVE` |
| V11 | An expert's output rejected by the screen | That expert `failed` `output_rejected`, counted against the quorum |
| V12 | Quorum reached, a non-mandatory expert failed, no blocker | Verdict computed, the failure listed; event `review_degraded` |
| V13 | Invalid expert selection (§3.2) | Refused before admission, `400 invalid_expert_selection`; no review |
| V14 | Every expert succeeds, quorum reached, the consolidator succeeds; no blocker, no `manipulation_attempt`, no mapping defect, `insufficient_evidence` false | `PASSED` |
| V15 | The consolidator returns an item of severity `blocker` that no expert raised | `REJECTED` |
| V16 | The consolidator reports `insufficient_evidence`, no blocker | `INCONCLUSIVE` |
| V17 | A mapping defect that involves no established blocker (for example an unknown id), no blocker | `INCONCLUSIVE` |
| V18 | A mapping defect that involves an established blocker (for example a dismissal of an established blocker without a reason, `dismissal_without_reason`) | `REJECTED` |
| V19 | An established blocker neither covered nor dismissed (`blocker_unmapped`) | `REJECTED` |

Rows V01–V12 reproduce A0014's normative table; V14–V19 make explicit outcomes of A0014's verdict rule (steps 1 to 3) that the table leaves implicit. Every row that ends `completed` (V02, V04–V10, V12, V14–V19) must produce a valid `Review`, `Record` and `committee-session` export (§13); the B3 test of each row validates all three against the contract, V02 included with a consolidator timeout (no provider response, unknown usage) and with a `manipulation_attempt` and no consolidator response.

With the verdict the rule stores `verdict_reason` (`VerdictReason`, required for `completed`, forbidden otherwise): the first condition, in the rule's order, that decided it. `REJECTED`: `manipulation_attempt`, `blocker_item`, `established_blocker_not_dismissed`, `mapping_defect_on_blocker`, `consolidator_failed_with_blocker`. `INCONCLUSIVE`: `quorum_not_reached`, `mandatory_expert_failed`, `insufficient_evidence`, `blocker_dismissed`, `mapping_defect`. `PASSED`: `no_defect`. Each row's test asserts the reason too.

Quorum and mandatory experts are always the panel's (§3.2). Property tests (Hypothesis): no `PASSED` when an established blocker or a `manipulation_attempt` exists; adding a blocker never improves the verdict.

## 6. Money and spend

### 6.1 Types and rounding

- `MoneyAmount`: decimal string ≥ 0, at most six decimals, no upper bound on the integer part (at most 40 characters). Costs, estimates, remaining budgets: a charge after a level-3 divergence may exceed every cap (§7.4) and must stay representable.
- `PositiveMoneyAmount`: decimal string > 0, at most six integer digits and six decimals, every representation of zero refused (`"0"`, `"0.0"`, …, `"0.000000"`). `budget_usd`, caps, prices.
- Arithmetic in `Decimal` at full precision; every amount reserved or charged is rounded up to 0.000001 USD (`ROUND_CEILING`).

### 6.2 Caps

Four caps, the lowest wins (A0014): the request's `budget_usd`, the panel's `cost_cap_usd` (≤ the server's maximum panel cap), the client's daily cap, the service's daily cap. Days are UTC. Daily spend is the sum of `charged_usd` of `RESERVED`, `DISPATCH_INTENT`, `SETTLED` and `UNKNOWN` rows of the day (A0017 invariant 2).

### 6.3 Reservation formula

For each model call, the gate reserves, with the catalogue version in force:

```text
input_tokens_bound = ceil(tokens_per_byte × bytes(full rendered request)) + overhead_tokens
max_input_price    = max(input, cache_write_5m, cache_write_1h, cache_read)
reserved_usd       = ceil6( input_tokens_bound × max_input_price / 1e6
                          + max_tokens × output / 1e6 )
```

Every input token is reserved at the highest of the four input prices, because the catalogue imposes no order between them and the provider decides which tokens are read from or written to the cache. Output, thinking included, is bounded by `max_tokens`. Property (B3, Hypothesis): for every catalogue the schema accepts and every usage within the bounds (`input + cache_read + cache_write ≤ input_tokens_bound`, `output ≤ max_tokens`), `reserved_usd ≥ actual_usd`; a usage beyond the bounds is a level-3 divergence (§7.4), not a normal run. Regression example: prices input 2, output 1, cache write 5 min 3, cache write 1 h 4, cache read 5 (USD per million tokens), 100 000 input tokens read from the cache and no output: actual 0.50, reserved 0.50 (a reservation that ignored `cache_read` would give 0.40).

The full rendered request is the private prompt, the context, the delimiters, the artifact, the question, expert findings for the consolidator, and the structured-output schema (A0014 invariant 3). The reservation is taken against the four caps in one `BEGIN IMMEDIATE` transaction, or the expert or review stops with `budget_exceeded`.

### 6.4 Reserved, actual and charged

Each attempt records:

| Field | Meaning |
|---|---|
| `reserved_usd` | The worst case reserved by the gate |
| `actual_usd` | Cost from the provider's usage at the catalogue price; `null` when the usage is unknown |
| `charged_usd` | Held against the caps: `reserved_usd` from the reservation's creation until it is settled (`RESERVED` and `DISPATCH_INTENT` rows count in full); `0` once `RELEASED`; `actual_usd` on a normal settlement; the higher of reserved and actual on `model_mismatch` or `usage_overrun`; `reserved_usd` when the usage is unknown |
| `reconciliation_status` | `not_needed`, `pending`, `reconciled` |
| `usage` | The provider's token counts; `null` when the usage is unknown (no response, or a response without usage) |
| `attempt_id` | The ledger row's opaque id (UUID), exposed in `ModelCall` and carried by the reservation events, so that the record, the ledger and the events can be reconciled |

Aggregation for a review: `reserved_usd` and `charged_usd` are summed; `actual_usd` is the sum only when every attempt has a known actual cost, and `null` otherwise; `reconciliation_status` takes the highest priority present (`pending` over `reconciled` over `not_needed`), never a sum; `usage` is the sum of the attempts' usage when every attempt's usage is known, and `null` otherwise, like `actual_usd`. No token count is estimated. Dashboards show actual and charged amounts separately.

### 6.5 Spend state

`OK` or `RECONCILIATION_REQUIRED`, stored, so it survives a restart. It enters `RECONCILIATION_REQUIRED` on a level-3 divergence (§7.4). In that state no new model call starts, running reviews stop at their next gate with `spend_reconciliation_required`, `POST /v1/reviews` answers `503 spend_reconciliation_required`, and reads stay available. The owner clears it through configuration after reconciling against the provider's usage report (runbook, C1); no HTTP path does it (A0004 invariant 5). Event `reservation_reconciled`.

## 7. Model calls

### 7.1 Client construction

Only `src/areopagus/model/` imports `langchain_anthropic` or `anthropic` (A0002). The client is built as:

```python
ChatAnthropic(
    model=<model of the node>,          # from the bundle, checked against the catalogue
    max_tokens=<max_tokens of the node>,
    effort=<effort of the node>,         # alias of `reasoning_effort`; sets output_config.effort
    max_retries=0,                       # A0007 invariant 4
    http_client=<egress sync client>,    # src/areopagus/egress/, trust_env=False
    http_async_client=<egress async client>,
    api_key=<read from the mounted file>,
)
structured = client.with_structured_output(<Pydantic schema>, method="json_schema", include_raw=True)
```

`method="json_schema"` is required: the default `function_calling` uses a forced tool call, which A0016 invariant 1 forbids. No `betas`, no `model_kwargs` in v1. In `langchain-anthropic` 1.9.3, `ChatAnthropic.reasoning_effort` (alias `effort`) configures `output_config.effort`; without it the model runs at its default effort, so the node's effort would be ignored silently (verified in the package source on 2026-12-23; B2 checks it again for the pinned version).

### 7.2 Level 1: names banned in code

An AST check (from B2) refuses in `src/`: `fallbacks`; any string starting with `server-side-fallback-`; `BetaRefusalFallbackMiddleware`; `BetaFallbackState`; `with_retry`; `with_fallbacks`; `RetryPolicy` and the keyword `retry_policy`; `ChatAnthropic(...)` with `max_retries` other than `0`; `with_structured_output(...)` without `method="json_schema"`; any of these names as a key of `model_kwargs` or as a keyword argument. The "resumable messages" resume token is added under the name B2 finds.

### 7.3 Level 2: the final HTTP request

The `httpx` transport of `src/areopagus/egress/` receives each attempt's binding from the gate: `attempt_id`, model, `max_tokens`, effort, catalogue and price versions. Before any byte is sent, after LangChain and the SDK have built the request, it refuses unless:

- the host is the provider's API, the method `POST`, the path the Messages path;
- the JSON body has only keys of the allow list: `model`, `max_tokens`, `messages`, `system`, `output_config`, `thinking`, `metadata`, `stream` (checked against the pinned SDK in B2; a key the SDK always sends is added only by a reviewed change of this list);
- `model`, `max_tokens` and `output_config.effort` equal the binding;
- the `anthropic-beta` header holds only allowed betas; the list is empty in v1;
- no `tools`, no `tool_choice`, no `fallbacks`;
- the attempt's ledger row is still `RESERVED`.

Then the transport performs `RESERVED → DISPATCH_INTENT` as one conditional update, committed before sending, that also checks the review: `UPDATE ledger SET state = 'DISPATCH_INTENT' … WHERE attempt_id = ? AND state = 'RESERVED' AND EXISTS (SELECT 1 FROM reviews WHERE review_id = ? AND status = 'running' AND cancel_requested = 0)`. A cancel committed between the reservation and the send therefore stops the call: the row goes `RESERVED → RELEASED` and no request leaves. Only the request whose update changed one row sends. Every other request for the attempt (concurrent duplicate, SDK retry, middleware retry, request after a timeout or after settlement) finds no `RESERVED` row and is refused without touching the ledger.

| Situation | Ledger |
|---|---|
| First request refused by a check, before any dispatch intent | `RESERVED → RELEASED`; expert `request_rejected`; event `request_rejected` |
| Duplicate request refused after the dispatch intent | No change to the attempt's row |
| Valid response to the first request | `DISPATCH_INTENT → SETTLED` |
| Usage of the first request never received | `DISPATCH_INTENT → UNKNOWN` |
| Attempt already `SETTLED`, `RELEASED` or `UNKNOWN` | No transition |

Invariant: **at most one provider request per attempt**, exactly one once the send has started. A crash after the dispatch intent and before the send leaves zero requests and an `UNKNOWN` row after recovery (conservative, A0017).

Tests (B2), on the fake provider: a cancel committed after the reservation and before the dispatch intent (no request reaches the fake, the row is `RELEASED`); two concurrent requests for one attempt; a second request after a timeout of the first; a second request after settlement; a crash after `DISPATCH_INTENT` and before the response. In each case at most one request reaches the fake provider, and the duplicate leaves the first request's ledger state unchanged.

### 7.4 Level 3: the response

The model node checks that the returned `model` equals the binding, that no content block has type `fallback`, that `usage.iterations` holds only the expected message, and that the usage stays within the reserved bounds: `input_tokens + cache_read_input_tokens + cache_creation_input_tokens ≤ input_tokens_bound` and `output_tokens ≤ max_tokens`. On a model divergence the expert fails `model_mismatch`; on a usage beyond a bound it fails `usage_overrun` (event `usage_overrun`). In both cases: `charged_usd` is the higher of the reservation and the actual cost at the actual model's catalogue price, or the reservation with `UNKNOWN` if that price or the usage is missing; a charge above the reservation counts against the daily caps even beyond them and emits `cap_overrun`; the spend state becomes `RECONCILIATION_REQUIRED` (§6.5).

Tests: B2 (substituted model, `fallback` block, extra iteration, input usage one token above `input_tokens_bound`, output usage one token above `max_tokens`, on the fake provider, each following this path); B3 (settlement above the reservation, `cap_overrun`, `RECONCILIATION_REQUIRED` across a restart).

### 7.5 Refusals, truncation, errors

`stop_reason: refusal` (HTTP 200) → `provider_refusal`; `stop_reason: max_tokens` → `output_truncated`; an output that does not validate → `output_invalid`, never repaired (A0007); an HTTP error → `provider_error`; a timeout → `timeout`. None is retried. A fallback declared by the panel is a separate node behind its own gate and reservation (A0007 invariant 4), recorded in `models[].fallback_used`.

## 8. Model catalogue and bundle

### 8.1 Authority

| Data | Authority |
|---|---|
| Allowed models, reservation prices, verified input bounds, output limits, supported efforts, permitted fallback pairs | Approved model catalogue (server configuration, owner) |
| Service daily cap, maximum panel cap, context size limit | Server configuration |
| Panel composition, mandatory experts, quorum, verdict rule id, model per node (from the catalogue), effort, `max_tokens`, panel cap | Bundle |
| Prompts, contexts, canaries | Bundle (private) |

A bundle cannot authorise a model, set or lower a price, or weaken an input bound (A0014 invariant 3, amended by A3). No paid call runs without a verified input bound and an approved price: a catalogue entry without `input_bound` is accepted only with `provider: fake`.

### 8.2 Disable versus remove

A model is disabled with `enabled: false`: it stays in the catalogue for history and cost, and the gate refuses any new reservation for it (`model_not_allowed`). Removing a model is refused while an active bundle references it; the reloaded catalogue is rejected (`catalogue_rejected`) and the previous one stays in force.

### 8.3 Reload

The bundle is loaded at start-up only in v1. The catalogue is reloaded like the client file (A0004 invariant 5): a valid new file is applied; an invalid one is refused with an event and the previous one stays. A new catalogue is also refused (`catalogue_rejected`) if the active bundle would break a loader invariant against it (§8.4): a referenced model removed, a node's `max_tokens` above the new `max_output_tokens`, a node's effort no longer supported, a declared fallback pair no longer permitted, an input bound removed with the real provider. `enabled: false` stays an accepted change: the gate refuses the model's new reservations (§8.2). So a reload never leaves a bundle that the next start-up would refuse.

| Element | Rule for a running review |
|---|---|
| Panel composition, prompts, context, verdict rule, bundle version | Fixed at admission |
| Model authorisation (`enabled`, presence) | Checked again by the gate before each reservation |
| Prices and input bound | Those of the catalogue version in force at reservation |
| Reservations already made | Never rewritten; each attempt keeps its catalogue and price versions |

### 8.4 Loader invariants (B1)

| Invariant | Schema | Loader |
|---|:---:|:---:|
| Types, formats, enums, numeric bounds, required fields | ✓ | |
| No additional properties | ✓ | |
| Consolidator fully defined | ✓ | ✓ |
| Ids unique per collection (panels, experts in a panel, contexts, catalogue models) | | ✓ |
| `consolidator` reserved: no expert id equals it, so that a node id in model calls, estimates and events names one node | ✓ | |
| `verified_on` is a real calendar date, not only its shape (`2026-02-31` refused; negative test) | | ✓ |
| Expert, consolidator and fallback models present in the catalogue | | ✓ |
| Fallback pair permitted by the catalogue | | ✓ |
| Quorum ≤ number of experts | | ✓ |
| `max_tokens` ≤ the catalogue's `max_output_tokens` | | ✓ |
| Effort supported by the model | | ✓ |
| Panel cap ≤ the server's maximum panel cap | | ✓ |
| File paths relative, resolved with symbolic links inside the bundle root, regular files | | ✓ |
| Exactly one canary line per prompt file, at least 128 random bits, canaries distinct | | ✓ |
| Context size ≤ `max_bytes` ≤ the server's limit | | ✓ |
| Input bound present for every model, unless `provider: fake` | | ✓ |

A refused bundle or catalogue emits `bundle_rejected` or `catalogue_rejected` with a code and the failed rule, never the value. A refused bundle at start-up stops the process (A0005 invariant 2).

### 8.5 Canaries

The manifest holds no canary. Each prompt file carries exactly one line `areopagus-canary: <value>` (value: at least 32 hex characters from a cryptographic generator, generated in the private bundle repository). The loader extracts the canaries and leaves the line in the prompt, so a model that quotes its instructions quotes the canary too. Outputs containing a canary or a long verbatim span of a prompt fail with `output_rejected` (A0005 invariant 6, A0015 invariant 10).

## 9. Observability

### 9.1 Events

The events required by the ADRs are in `observability/README.md`, which also lists those named here. Telemetry labels stay low-cardinality: the collector promotes only `service_name` and `event` to Loki labels; `review_id`, `client_id` and other fields stay in the record body, and no metric is labelled with a review id.

| Event | When | Fields |
|---|---|---|
| `client_file_reloaded`, `client_file_refused` | A client file is applied or refused (A0004 inv. 5) | `outcome`, client count, `code` |
| `catalogue_reloaded`, `catalogue_rejected`, `bundle_rejected` | The catalogue or bundle is applied or refused | `code`, failed rule |
| `store_unavailable` | Admissions stop (A0017 inv. 7) | `code` |
| `retention_purged` | A purge run ends (A0017 inv. 5) | counts per class |
| `backup_completed`, `backup_failed` | The daily backup ends (A0017 inv. 6) | `duration_ms`, `code` |
| `ledger_recovered` | Start-up recovery of the ledger (A0017 inv. 2) | counts per transition |
| `reservation_created`, `reservation_settled`, `reservation_released`, `reservation_unknown`, `reservation_reconciled` | Each ledger transition | `review_id`, `attempt_id`, `expert`, `model`, `cost_usd`, `code` |
| `request_rejected` | Level 2 refuses a request | `expert`, `model`, rule |
| `model_mismatch`, `usage_overrun`, `cap_overrun`, `spend_reconciliation_required` | §7.4, §6.5 | `expert`, `model` (bound), `cost_usd` |
| `idempotency_replayed`, `idempotency_conflict` | §3.3 | `client_id`, `review_id` |
| `review_cancel_requested` | Cancel accepted for a running review | `review_id`, `client_id` |
| `review_cancelled` | Terminal: `cancelled` (A0008 inv. 3, amended) | `review_id`, `client_id`, `duration_ms`, `cost_usd`, `outcome`, `event_id` |
| `review_degraded` | Quorum reached with a non-mandatory expert failed | `review_id`, failed count |
| `rate_limited` | A client rate limit refused a request | `client_id` |

Terminal events carry `event_id` (§4.3).

### 9.2 Sentinel test paths (A0008 invariant 7)

The sentinel is in every caller-controlled field and in the fake provider's error bodies and outputs. The test forces each path and asserts that the sentinel appears nowhere in the in-memory exporter, stdout, stderr, response bodies, or the failure fields of stored records.

| # | Path |
|---|---|
| S01 | Unknown property |
| S02 | Unknown property whose name contains the sentinel |
| S03 | Wrong type |
| S04 | Each size limit |
| S05 | Invalid path parameter |
| S06 | Invalid query parameter |
| S07 | Missing and invalid `Idempotency-Key`, and a key containing the sentinel |
| S08 | Malformed, unknown and disabled client key |
| S09 | Missing scope |
| S10 | Invalid expert selection naming the sentinel as an expert |
| S11 | Invalid cursor holding the sentinel |
| S12 | Scan refusal of each category |
| S13 | Each budget refusal |
| S14 | Rate limit |
| S15 | `queue_full` |
| S16 | `observability_unavailable` at admission and between calls |
| S17 | `idempotency_conflict` |
| S18 | Replay |
| S19 | Provider 4xx and 5xx with the sentinel in the body |
| S20 | Provider timeout |
| S21 | `refusal` with the sentinel in `stop_details` |
| S22 | Truncated output |
| S23 | Invalid structured output quoting the sentinel |
| S24 | Output screen rejection by canary |
| S25 | Consolidator failure |
| S26 | Each mapping defect |
| S27 | `request_rejected` |
| S28 | `model_mismatch`, `usage_overrun`, `cap_overrun`, `spend_reconciliation_required` |
| S29 | Failure of `record` |
| S30 | Failure of each ledger write and of reconciliation |
| S31 | Failure in each non-model node |
| S32 | Cancellation of a queued and of a running review |
| S33 | Start-up recovery of `queued` and `running` reviews |
| S34 | Client-file reload refused |
| S35 | Bundle and catalogue load refused, with the sentinel in a prompt file and in a manifest value |
| S36 | OTLP export failure |
| S37 | An unhandled exception in a route |
| S38 | Each record format of a review holding the sentinel (failure fields only; content tables hold content by design) |
| S39 | A record after content purge: no content field at any depth (`artifact`, `question`, `findings[].assessment`, item `title` and `detail`, blocker `title` and `rationale`, consolidation `summary` and `disagreements`, dismissal `reason`), in `json`; `markdown` and `committee-session` answer `410` |

## 10. Store

One SQLite database through `sqlite3`, WAL, explicit `busy_timeout`, one connection owned by `src/areopagus/store/` (A0017). Tables (B3 fixes columns and indexes):

| Table | Content |
|---|---|
| `schema_version` | Applied migrations |
| `reviews` | One row per review: ids, client, status, verdict, failure, cancel flag, versions, timings, `content_purged_at` |
| `review_content` | Artifact, title, question, findings, consolidation text (purged after retention) |
| `idempotency_keys` | `(client_id, key)` unique, canonical body digest, review id, expiry |
| `ledger` | One row per attempt: state, reserved, actual, charged, reconciliation status, catalogue and price versions, model bound and returned |
| `outbox` | Terminal events: `event_id`, payload without content, delivered flag |
| `service_state` | Spend state, store state |

Purge removes every content field at once, at every depth (S39), and sets `content_purged_at` on the review; the contract refuses a purged `Record` that still carries one. Retention (A0017 invariant 5): content 90 days; verdict, counts, categories, costs, metrics and versions two years; idempotency keys as §3.3; backups 30 days.

## 11. Configuration

Runtime configuration, read and validated at start-up (A0007 invariant 1). Names are fixed by B1; the initial defaults below are configurable.

| Setting | Initial default |
|---|---|
| Model call timeout | 300 s |
| Review total timeout | 1800 s |
| OTLP export interval | 10 s |
| Observability grace period (`DEGRADED` → `UNAVAILABLE`) | 60 s |
| In-memory event buffer in `DEGRADED` | 10 000 events |
| Heartbeat interval | 60 s |
| Queue capacity (`queued` reviews) | 20 |
| `max_concurrency` of expert nodes | 4 (B3 verifies the mechanism) |
| Client rate limit (from the client file) | 60 requests per minute |
| Service daily cap, maximum panel cap | Required, no default |
| Context size limit | 1 MiB |
| Retention: content, metadata, backups | 90 days, 730 days, 30 days |
| SQLite `busy_timeout` | 5000 ms |
| Provider mode | `real` or `fake`; `fake` only in tests and development |

Secrets are files (A0003 invariant 5): provider key, client file, forbidden-strings list, backup encryption key, collector credentials (A0013 invariant 9).

## 12. Versions to pin

Recorded on 2026-12-23 for information; B1 and B2 check them again on PyPI and pin exact versions (A0006).

| Package | Latest on 2026-12-23 | Pinned in |
|---|---|---|
| `fastapi` | 0.168.4 | B1 |
| `langchain-anthropic` | 1.9.3 | B2 |
| `langchain-core` | 1.9.6 | B2 |
| `langgraph` | 1.3.6 | B3 |
| `anthropic` | 2.25.0 | B2 |

## 13. The `committee-session` export

Mapping of a `completed` review (A0014 invariant 8). Consumers: the governance tooling's meeting logging (Epic D) and, indirectly, the verdict line of a dossier checked by G3, written by the owner from the export.

The export is computed only from the persisted `Record` (tables `reviews`, `review_content`, `ledger`), by a deterministic function, so that it can be reproduced from the store until content purge; after purge it answers `410 content_purged`. A field whose source is absent takes the value of the last column; nothing is invented or estimated. Every `completed` review that §5 allows is exportable, including one whose consolidator failed (V02).

| Export field | Persisted source | Transformation | Value when unavailable |
|---|---|---|---|
| `session_id` | `review.session_id` | none | always present |
| `timestamp` | `review.timing.finished_at` | none | always present for `completed` |
| `question` | `question` | none | export refused after purge (`410`) |
| `session_type` | `review.type` | none | always present |
| `issue_ref` | `review.reference.issue` | none | `null` |
| `experts_used` | `review.experts_used` | none | always present |
| `expert_versions` | panel version per expert, from `review.versions.panel` | `{expert_id: "<panel id>@<version>"}` | always present |
| `model` | `models[]` row of node `consolidator`, last attempt | its `returned_model` | `null` when the consolidator received no provider response or did not run; never the requested model |
| `finops.actual_usd`, `finops.charged_usd` | `review.cost` | none | `actual_usd` `null` when one attempt has unknown usage (§6.4) |
| `finops.input_tokens`, `output_tokens`, `cache_read_tokens` | `review.cost.usage` | none | `null` when `review.cost.usage` is `null` |
| `advisory_only`, `human_review_required`, `engine`, `export_version` | constants | `true`, `true`, `areopagus`, `1` | — |
| `expert_opinions[].expert_id` | `findings[].expert` | one entry per expert of `experts_used`, failed experts included | — |
| `expert_opinions[].score`, `confidence` | none in the `Record` | — | `null` |
| `expert_opinions[].key_findings` | `findings[].items[].title` | in finding-id order | `[]` for a failed expert |
| `expert_opinions[].evidence_refs`, `risks`, `recommendations` | none in the `Record` | — | `[]` |
| `verdict.status` | `review.verdict` | none | always present |
| `verdict.code` | `review.versions.verdict_rule` | none | always present |
| `verdict.reason` | `review.verdict_reason` | none | always present for `completed` |
| `verdict.consensus_strength` | none in the `Record` | — | `null` |
| `verdict.areas_of_agreement`, `for`, `against`, `recommendations` | none in the `Record` | — | `[]` |
| `verdict.areas_of_dissent` | `consolidation.disagreements` | none | `[]` when the consolidator failed or did not run |
| `verdict.blockers` | `review.blockers[].title` | in blocker-id order | `[]` when there is no blocker |

A field that has no source today gets one only if a later Story adds it to the persisted `Record` and to this table: a change of `api/openapi.yaml`, a sensitive path. The contract test (A0014 invariant 8) validates the export of every `completed` row of §5 against `CommitteeSession`.

Fields that only today's engine produces (retrieval statistics, dual-model markers) are added with explicit empty values once their exact names are confirmed from a sanitised sample (B5); nothing is invented. Adding them is a change of `api/openapi.yaml`, a sensitive path.

## 14. Open items

| Item | Owner | Stop rule |
|---|---|---|
| Middleware runs before routing for every `/v1/*` request, unknown paths included | B1 | If not, B1 stops and returns to the committee |
| The router matches `/v1/reviews/{review_id}:cancel` | B1 (routing test) | If not, the path becomes `/cancel` through an amendment of A0014 |
| `max_concurrency` bounds a `Send` fan-out | B3 | Otherwise a semaphore in the expert node; if neither, B3 stops |
| The egress transport can validate and commit the dispatch intent before the first byte | B2 | If not, B2 stops and returns to the committee |
| Name of the "resumable messages" resume token | B2 | Refused anyway by the allow list; B2 records the name |
| The request-key allow list matches the pinned SDK | B2 | A missing key is added by a reviewed change, never by widening the check |
| Input bound per allowed model | B2 | No paid call without it |
| Names of the engine-specific `committee-session` fields | B5 | Not exported until confirmed |
| The structural validation of `api/openapi.yaml` and both schemas, the resolution of every internal `$ref`, the synthetic instances and the contract lint of P15 (plan of A3, §7) become permanent checks | B1 (contract tests in CI) | B1 does not close without them; `openapi-spec-validator` alone is not enough, since it does not report an unresolved internal `$ref` (PR review of A3) |
| Native structured output through the pinned `langchain-anthropic` | B2 | If unavailable, B2 stops (A0016 invariant 1) |
