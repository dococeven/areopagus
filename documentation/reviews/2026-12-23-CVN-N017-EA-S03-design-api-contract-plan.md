# Plan — `CVN-N017-EA-S03` — Design document, API contract and bundle schema

**Story**: `CVN-N017-EA-S03` (Epic A — Foundation, Story A3) · **wp**: `wp#289` · **Issue**: #5 · **Date**: 2026-12-23 · **Revision**: 3

> Self-contained and public: nothing that may not be sent to an external model provider (A0012 invariant 4). No host, cluster, registry, key, real prompt, personal data or content of another repository. Examples use `example.invalid`. Every departure is marked **[DEPARTURE Dn]** and listed in §10.
>
> **History.**
> - Revision 1 (2026-12-23): `REJECTED`, manual committee session `9effab85`, no meeting recorded. Blockers: B1, a caller's expert selection could weaken quorum and mandatory experts; B2, model-switch detection after dispatch did not cover spend above the reservation; B3, the bundle set its own prices and input bounds. Corrections M1–M8, and three inconsistencies in `COMMITTEE_CONTEXT.md` v7.
> - Revision 2 (2026-12-23): answers every finding of `9effab85`. The traceability table is §12. The main changes: §3.3.3 (expert selection), §3.3.8 (three levels of model-switch control, with the egress transport as the last check before the network), §3.3.7 (an approved model catalogue outside the bundle), §3.3.4 (budget codes without 402), §3.3.5 and §3.3.6 (replay and cancellation), §3.3.12 (representations and lifecycle constraints), §3.3.13 (HTTP headers and error precedence), §7 (test matrix), and `COMMITTEE_CONTEXT.md` v8.
> - Revision 2 (2026-12-23): `REJECTED`, manual committee session `89f7ce1c`, no meeting recorded. B1, B3 of `9effab85` and M1, M3, M5–M8 closed; Q1–Q7 validated. Blockers: B1, the idempotency lookup came after validation against mutable configuration; B2, a refused duplicate request could release a reservation already in `DISPATCH_INTENT`. Corrections M1–M6.
> - Revision 3 (2026-12-23): focused correction of `89f7ce1c`, traceability in §12. Changes: §3.3.13 (order of checks), §3.3.8 (atomic dispatch), §3.3.3 (money types and rounding), §3.3.8a (reserved, actual and charged amounts), §3.3.7 (catalogue reload), §3.3.4 (separate code enums), §3.3.6a (terminal event delivery), §7 (P4, P15).

## 1. Goal and scope

**Context** (for a reader without the repository): Areopagus is a hosted, API-first review service. An authenticated client submits one self-contained artifact, an explicit question, a review type, a panel and a context; a panel of LLM experts and a consolidator run as a LangGraph graph against one model provider; code computes the verdict (`PASSED`, `REJECTED`, `INCONCLUSIVE`) and stores an auditable record. Stories A1 and A2 delivered the governance layer: seventeen ADRs (A0001–A0017), guardrails G1–G6, CI, GitHub settings and the observability probe. There is no application code yet.

**This Story** writes the documents that the code of Epic B implements: the design document, the hand-written API contract, the bundle schema (the contract between this repository and the private bundle of panels, prompts and contexts, A0005), and the schema of the approved model catalogue (§3.3.7). It adds no application code and no dependency.

**In scope.**
- `documentation/design/areopagus.md`: patterns, versions, parameters and every name the ADRs leave open (§3.3).
- `api/openapi.yaml`: OpenAPI 3.1.2, written by hand. Endpoints, scopes, headers, request and response schemas with lifecycle constraints, `problem+json` codes, `Idempotency-Key`, the `committee-session` export schema.
- `api/schemas/bundle.schema.json` and `api/schemas/model-catalogue.schema.json`: JSON Schema 2020-12.
- `observability/README.md`: the event names fixed by the design document.
- ADR amendments of Q3 and Q5 (A0008 invariant 3, A0014 invariant 3 wording), with `documentation/adr/index.md`.
- `documentation/process/COMMITTEE_CONTEXT.md` v8: the amendments, and the three corrections of §3.3.14.

**Exit.** The plan has the verdict `PASSED`. The PR carries a `pr_review` with verdict `PASSED`, because `api/` and `COMMITTEE_CONTEXT.md` are `sensitive` paths (G5). The one-shot validations of §7 are recorded in the PR with their exact commands and versions.

**Out of scope.**
- Application code, `pyproject.toml`, `uv.lock`, contract tests run against a server (B1).
- The synthetic bundle and catalogue under `tests/fixtures/`, the loader and `make bundle-check` (B1).
- The input bound value per model (B2 exit criterion, A0014 invariant 3): the catalogue schema holds the field and makes it mandatory for a paid call, B2 fills it.
- Graph, store, scan, estimate, cancel and export implementations (B2–B5).
- The private bundle, the production catalogue and their repository (C3).

**Carried obligations** (from `documentation/process/CLAUDE_CODE_SESSIONS.md`):
- [ ] Patterns, versions and parameters live in the design document and configuration, not in ADRs (A1 plan §11, O-5.2). Proof: §3.3.11 lists where each pattern or parameter goes. The two ADR amendments state decisions (a terminal event, the authority over prices), not parameters.

## 2. Verified facts

**Confirmed (checked on 2026-12-23):**

1. **FastAPI** latest release 0.168.4, released 2026-12-21, requires Python ≥ 3.11 (<https://pypi.org/project/fastapi/>). For information; B1 pins it.
2. **FastAPI** "If you want to disable the OpenAPI schema completely you can set `openapi_url=None`, that will also disable the documentation user interfaces that use it"; `docs_url=None` and `redoc_url=None` disable each UI (<https://fastapi.tiangolo.com/tutorial/metadata/>, <https://fastapi.tiangolo.com/how-to/conditional-openapi/>).
3. **FastAPI** overrides of the default handlers are registered for `RequestValidationError` and for Starlette's `HTTPException`: "when you register an exception handler, you should register it for Starlette's `HTTPException`" (<https://fastapi.tiangolo.com/tutorial/handling-errors/>).
4. **FastAPI** middleware "works with every **request** before it is processed by any specific *path operation*", and "the last middleware added is the *outermost*" (<https://fastapi.tiangolo.com/tutorial/middleware/>).
5. **Pydantic** `extra="forbid"`: "Providing extra data is not permitted, and a ValidationError will be raised"; the default is `'ignore'`. Its error carries `input_value`, so a validation error quotes the input (<https://pydantic.dev/docs/validation/latest/api/pydantic/config/>). This is why A0008 invariant 5 bans the error's `input`, and why §3.3.4 never returns a caller-supplied property name.
6. **langchain-anthropic** 1.9.3 (2026-12-22), **langchain-core** 1.9.6 (2026-12-21), **langgraph** 1.3.6 (2026-12-22), **anthropic** 2.25.0 (2026-12-22), from their PyPI pages (<https://pypi.org/project/langchain-anthropic/>, <https://pypi.org/project/langchain-core/>, <https://pypi.org/project/langgraph/>, <https://pypi.org/project/anthropic/>). For information; B1 and B2 pin.
7. **`ChatAnthropic.with_structured_output`**: `method: Literal['function_calling', 'json_schema'] = 'function_calling'`. `'function_calling'` (the default) "Use[s] forced tool calling"; `'json_schema'` "Use[s] Claude's dedicated structured output feature" (<https://reference.langchain.com/python/langchain-anthropic/chat_models/ChatAnthropic/with_structured_output>). **Consequence:** the default contradicts A0016 invariant 1. The design document requires `method="json_schema"`, and the request check of §3.3.8 refuses a request carrying `tools` or `tool_choice`.
8. **`ChatAnthropic`** takes `max_retries`, `http_client` and `http_async_client` ("Pass an HTTP client to change how requests are sent"), `betas` and `model_kwargs`; "Any param which is not explicitly supported will be passed directly to" the SDK's `messages.create` (<https://reference.langchain.com/python/langchain-anthropic/chat_models/ChatAnthropic>). **Consequence:** a parameter can reach the provider without being named in our code, so the decisive check is on the final HTTP request (§3.3.8, level 2), not on the code.
9. **Provider structured outputs**: `output_config.format` with `type: "json_schema"`, stable, no beta header; "The `output_format` field is deprecated" (<https://platform.claude.com/docs/en/build-with-claude/structured-outputs>).
10. **Provider refusals**: "A refusal has `stop_reason` set to `refusal`, and `stop_details` explains it"; "The HTTP status is still 200, so error handlers and automatic retries don't catch it" (<https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback>).
11. **Provider server-side fallback** (beta): request parameter `fallbacks` (`"default"` or a list of up to three `{"model": …}`), beta headers `server-side-fallback-2026-07-01` and `server-side-fallback-2026-06-01`; "The response names the model that answered"; a fallback adds a content block of type `fallback` and a `usage.iterations` entry of type `fallback_message` (<https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/server-side-fallback>, <https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/reference/fallback-models>).
12. **Provider client-side fallback** (beta, in the SDKs): Python `BetaRefusalFallbackMiddleware` with `BetaFallbackState`; it "retries a refused request on the next model in your list, from inside the SDK" (<https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/client-side-fallback>). Each retry is a new HTTP request, so it passes through our egress transport (level 2 of §3.3.8). Fallback credits are redeemed on the caller's own retry and switch no model by themselves (fallback-models page above).
13. **Provider `max_tokens`** is listed without the "optional" marker in the Messages request body (<https://platform.claude.com/docs/en/api/messages/create>). A0014 invariant 3 requires it explicitly on every call anyway.
14. **LangGraph** `Send` (`from langgraph.types import Send`) runs "the same node once per item, each with its own input"; `RetryPolicy` is set with `add_node(..., retry_policy=RetryPolicy())` (<https://docs.langchain.com/oss/python/langgraph/use-graph-api>). **LangChain** `with_retry()` and `with_fallbacks()` exist on every `Runnable` (<https://reference.langchain.com/python/langchain-core/runnables/base/Runnable>).
15. **OpenAPI**: published versions 3.1.0, 3.1.1 (2024-10-24), 3.1.2 (2025-09-19), 3.2.0 (2025-09-19) and 3.2.1 (2026-09-10) (<https://spec.openapis.org/oas/>, <https://spec.openapis.org/oas/v3.1.2.html>, <https://spec.openapis.org/oas/v3.2.1.html>). "OAS 3.1 inherits the parsing requirements of [JSON Schema Specification Draft 2020-12]" (<https://spec.openapis.org/oas/v3.1.1.html>). A Schema Object accepts keywords it does not define, so an unknown keyword in a schema is not a validation error of the document (session `9effab85`, M4; <https://spec.openapis.org/oas/v3.1.2.html>).
16. **RFC 9457**: media type `application/problem+json`; members `type`, `status`, `title`, `detail`, `instance`; "Problem type definitions MAY extend the problem details object with additional members"; clients "MUST ignore any such extensions that they don't recognize" (<https://www.rfc-editor.org/rfc/rfc9457.html>).
17. **Idempotency-Key**: `draft-ietf-httpapi-idempotency-key-header-09`, 2026-11-21, an active Internet-Draft, not an RFC. A missing key: "SHOULD reply with an HTTP 400"; a key reused with a different payload: "SHOULD reply with an HTTP 422"; a concurrent request with the same key: "SHOULD reply with an HTTP 409" (<https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/>).
18. **JSON Schema 2020-12** meta-schema `https://json-schema.org/draft/2020-12/schema` (<https://json-schema.org/draft/2020-12>).
19. **RFC 9110** (<https://www.rfc-editor.org/rfc/rfc9110.html>):
    - 202 means "accepted for processing, but the processing has not been completed".
    - On 503, "The server MAY send a Retry-After header field", whose value is an HTTP-date or a number of seconds.
    - 402 is "reserved for future use" (§15.5.3).
    - A server generating 401 must send `WWW-Authenticate` (§15.5.2).
    - A server generating 405 must send `Allow` (§15.5.6).
    - 404 may be used when a server does not wish to disclose that a forbidden resource exists (§15.5.4).

**Assumed (not re-verified):**
- The FastAPI version generates OpenAPI 3.1.0. This is irrelevant here, because generation is disabled (fact 2) and `api/openapi.yaml` is the only contract.

**Could not verify** (each with an owner Story and a stop rule):
- **Middleware order against routing and exception handlers.** The FastAPI page (fact 4) does not say whether a middleware runs for unknown paths or whether an exception it raises reaches FastAPI's handlers; the Starlette pages could not be fetched. A0004 invariant 3 already assumes the safe answer (the middleware builds its own `problem+json`). **Owner: B1.** Stop rule: if a middleware does not run before routing for every `/v1/*` request, including unknown paths, B1 stops and returns to the committee.
- **`max_concurrency` and LangGraph node fan-out.** `max_concurrency` is a `RunnableConfig` key documented for `Runnable.batch`; no page read confirms that it bounds the parallel nodes of a `Send` fan-out (A0016 invariant 4). **Owner: B3.** Stop rule: if it does not, B3 bounds concurrency with its own semaphore inside the expert node and records it; if neither is possible, B3 stops.
- **The path `POST /v1/reviews/{review_id}:cancel`** (A0014) with a literal `:cancel` after a path parameter in FastAPI's router. **Owner: B1** (a routing test), used in B5. Stop rule: if the router cannot match it, the path becomes `/v1/reviews/{review_id}/cancel` through an amendment of A0014, decided by the owner; it is not changed silently.
- **"Resumable Messages"** (beta): a refusal "can return a token to resume on another model"; the parameter name was not found. **Owner: B2.** The positive allow list of §3.3.8 refuses it whatever its name, because it is not on the list; B2 records the name for the documentation.
- **Where the egress transport can commit the dispatch intent.** §3.3.8 relies on the `httpx` transport of `egress/` validating the request and committing `DISPATCH_INTENT` immediately before sending. **Owner: B2.** Stop rule: if the pinned `httpx` and SDK do not let the transport do both before the first byte is sent, B2 stops and returns to the committee.

## 3. Approach

### 3.1 Order of work on the branch `docs/cvn-n017-ea-s03-design-api-contract`

1. After the plan verdict: the design document, section by section, in the order of §3.3.
2. `api/openapi.yaml` from the design document, then `api/schemas/bundle.schema.json` and `api/schemas/model-catalogue.schema.json`.
3. `observability/README.md`, the new event names.
4. The ADR amendments (Q3, Q5), `documentation/adr/index.md`, and `COMMITTEE_CONTEXT.md` v8 (G4 and §3.3.14).
5. The one-shot validations of §7, then `pre-commit run --all-files` and the repository's script tests.
6. PR, `pr_review` dossier, committee `pr_review`, CodeRabbit rounds.

### 3.2 File list

| File | Content |
|---|---|
| `documentation/design/areopagus.md` | New: the design document (§3.3) |
| `api/openapi.yaml` | New: the contract |
| `api/schemas/bundle.schema.json` | New: the bundle manifest schema (§3.3.7) |
| `api/schemas/model-catalogue.schema.json` | New: the approved model catalogue schema (§3.3.7) |
| `observability/README.md` | The events of §3.3.9; the sentence "named in the design document (A3)" replaced by the names |
| `documentation/adr/A0008-…md`, `documentation/adr/A0014-…md`, `documentation/adr/index.md` | Amendments Q3 and Q5, each with an amendment note |
| `documentation/process/COMMITTEE_CONTEXT.md` | v8: the amendments and §3.3.14 |

### 3.3 Design details

The design document holds every item below in full. This section gives the decisions the committee validates.

#### 3.3.1 Endpoints and scopes

| Method and path | Scope | Success | Notes |
|---|---|---|---|
| `POST /v1/reviews` | `reviews:create` | `202` `ReviewAccepted`; `200` on replay | `Idempotency-Key` required; `Location` (§3.3.13) |
| `GET /v1/reviews/{review_id}` | `reviews:read` or `reviews:read_all` | `200` `Review` | Own reviews; all with `reviews:read_all` |
| `GET /v1/reviews` | `reviews:read` or `reviews:read_all` | `200` `ReviewPage` of `ReviewSummary` | Filters `status`, `since` (RFC 3339), `reference_project`; pagination §3.3.13 |
| `POST /v1/reviews/{review_id}:cancel` | `reviews:cancel` | `200` or `202` `Review` (§3.3.6) | Own reviews only, even with `reviews:read_all` (A0004) **[DEPARTURE D1]** |
| `GET /v1/reviews/{review_id}/record?format=` | `reviews:read` or `reviews:read_all` | `200` | `markdown` (`text/markdown`), `json` (`Record`), `committee-session` (`CommitteeSession`) |
| `POST /v1/estimates` | `reviews:create` | `200` `Estimate` | Same body as a review; no review, no reservation, no model call **[DEPARTURE D4]** |
| `GET /v1/panels`, `GET /v1/panels/{panel_id}` | `catalog:read` | `200` | Names, roles, models, effort, versions, review types, quorum, mandatory flags; never prompt text (A0005 invariant 3) |
| `GET /v1/contexts` | `catalog:read` | `200` | Ids, versions, size in bytes; never content |
| `GET /healthz`, `GET /readyz` | none | `200` / `503` | In the contract with `x-internal: true`; not routed from the ingress (A0003 invariant 8). `readyz` returns the observability, store and spend states only |

**Scopes.** `reviews:read_all` grants every read that `reviews:read` grants, on every client's reviews; it grants no create and no cancel. A client holding both has the wider read. A review of another client, for a client without `reviews:read_all`, is `404 not_found` (fact 19). `catalog:read` gives the catalog endpoints only.

#### 3.3.2 Review lifecycle

`status`: `queued → running → completed | failed | cancelled`, and `queued → failed | cancelled` (A0014). A refusal before admission (validation, size, expert selection, rate, observability, scan, budget, queue) creates **no review**: it is a `problem+json` response and the event `review_refused`, and the `Idempotency-Key` is not consumed **[DEPARTURE D2]**. The constraints between `status`, `verdict`, `failure` and `cancel_requested` are in §3.3.12.

Every review result carries the versions of A0014 invariant 7: verdict rule, panel, context, bundle, model catalogue and its price version, build SHA, and per model call the model id returned by the provider.

#### 3.3.3 Request body, limits and expert selection

The body of framing §4.3: `type`, `panel`, `context`, `artifact` (`format` ∈ `markdown`, `json`, `text`, `diff`; `title`; `content`), `question`, optional `reference` (string labels `project`, `story`, `issue`, each ≤ 64 characters, matching `[A-Za-z0-9._#/-]+`), optional `experts`, optional `budget_usd`. Every object has `additionalProperties: false` (A0007 invariant 2).

Limits (framing H2, A0015 invariant 6): `content` ≤ 256 KiB in UTF-8, `question` ≤ 8 KiB, `title` ≤ 200 characters; a request body above 300 KiB is refused before parsing. `type` must be one of the panel's `review_types`. Money is a decimal **string** in every schema, never a JSON number, so that `Decimal` survives (A0014 invariant 3). Two types: `MoneyAmount` (≥ 0, pattern `^(0|[1-9][0-9]{0,5})(\.[0-9]{1,6})?$`) for costs, estimates and remaining budgets, which can be zero (a queued review, a cancel before any call, the fake provider); `PositiveMoneyAmount` (the same pattern, > 0) for `budget_usd`, caps and prices. Internal arithmetic keeps full `Decimal` precision; every amount reserved or charged is rounded **up** to 0.000001 USD (`ROUND_CEILING`), so rounding never lowers a reservation or a charge. `budget_usd` lowers, never raises, a cap (A0014 invariant 4).

**Expert selection (answers B1).** The `experts` field is kept, because it is part of the interface kept in v1 (framing §4.5, today's `EXPERTS=`), under these invariants:

1. A selection can only narrow the set of experts that run. It never changes the panel's quorum, its mandatory experts or its verdict rule. The verdict rule reads the **panel's** quorum and mandatory list, never values derived from the selection.
2. A valid selection:
   - has no duplicate id;
   - names only experts of the panel;
   - includes every mandatory expert;
   - has at least the panel's quorum of experts.
3. With `quorum: "all"`, the quorum is the whole panel, so the only valid selection is the whole panel. Omitting `experts` is the same as selecting the whole panel.
4. An invalid selection is refused before admission, `400 invalid_expert_selection`. The refusal says which rule failed (`duplicate`, `unknown_expert`, `mandatory_missing`, `below_quorum`), never which id.
5. The consolidator is not caller-selectable. It runs whenever the review reaches the consolidation stage and its gate passes (A0016 invariant 3); it does not run when no expert succeeded, after a cancel, or when a gate refuses. The result and the export record the selection (`experts_used`).

In the review's counterexample (five experts, two mandatory, quorum 3, selection of two non-mandatory experts), the request fails rules 2.3 and 2.4: `400 invalid_expert_selection`, no review, no cost.

#### 3.3.4 Errors (`application/problem+json`)

Every error has these members:
- `type`: `https://example.invalid/problems/<code>`, a stable identifier, not a link to fetch;
- `title`: fixed per code;
- `status`;
- `code`: an extension member (fact 16);
- `request_id`.

Optional extension members:
- `reason`: a fixed enum per code;
- `category`: scan refusals only;
- `retry_after_s`;
- `field`.

`field` is a JSON Pointer to a property **declared by the contract**, built from the schema, never from the input. An unknown property gives `reason: unknown_field` with no `field`, because a property name is itself caller-controlled (session `9effab85`, M7). Never `detail` text from an exception, a validation error's input, a provider body or a traceback (A0008 invariant 5).

| Status | `code` | When |
|---|---|---|
| 400 | `invalid_request` | Schema violation (`reason`: `unknown_field`, `wrong_type`, `missing_field`, `invalid_value`), `type` not in the panel, unknown panel or context, invalid path or query parameter |
| 400 | `invalid_expert_selection` | §3.3.3 |
| 400 | `idempotency_key_missing`, `idempotency_key_invalid` | No header, or not 1–128 visible ASCII characters |
| 400 | `invalid_cursor` | §3.3.13 |
| 401 | `unauthenticated` | Missing, malformed or unknown key, disabled client (A0004); `WWW-Authenticate` |
| 403 | `forbidden` | Key valid, scope missing (A0004) |
| 404 | `not_found` | Unknown path, review absent or of another client, unknown panel id |
| 405 | `method_not_allowed` | Known path, method outside the contract; `Allow` |
| 409 | `idempotency_conflict` | Same key, different canonical body (A0017 invariant 4; Q2 kept) |
| 409 | `not_exportable` | `committee-session` of a review not `completed` (A0014 invariant 8) |
| 410 | `content_purged` | `committee-session` or `markdown` record of a review whose content was purged (§3.3.12) |
| 413 | `payload_too_large` | A size limit of §3.3.3 |
| 415 | `unsupported_media_type` | Body not `application/json` |
| 422 | `artifact_rejected` | Pre-flight scan match, `category` ∈ `secret_pattern`, `high_entropy`, `forbidden_string`, `delimiter_collision` (A0015 invariants 2 and 7) |
| 422 | `request_budget_exceeded` | The admission estimate exceeds the request's `budget_usd` |
| 422 | `panel_budget_exceeded` | The admission estimate exceeds the panel's cap |
| 429 | `rate_limited` | Client rate limit; `Retry-After` |
| 429 | `client_budget_exceeded` | The client's daily cap cannot hold the estimate; `Retry-After` to the next UTC midnight |
| 500 | `internal_error` | Anything unexpected; type name in the event only |
| 503 | `service_budget_exceeded` | The service's daily cap cannot hold the estimate; `Retry-After` to the next UTC midnight |
| 503 | `queue_full`, `observability_unavailable`, `store_unavailable`, `spend_reconciliation_required` | A0014 invariant 9, A0013 invariant 2, A0017 invariant 7, §3.3.8; `Retry-After` when known |

No 402 (fact 19; session `9effab85`, M1).

Codes inside a review (not HTTP), in four separate enums of the contract:
- `ReviewFailureCode` (`failure.code` of a `failed` review): `interrupted`, `timeout`, `budget_exceeded`, `observability_unavailable`, `store_unavailable`, `spend_reconciliation_required`, `no_expert_succeeded`, `consolidator_failed`.
- `ExpertFailureCode` (an expert listed as failed): `output_rejected`, `output_invalid`, `output_truncated`, `provider_refusal`, `provider_error`, `timeout`, `request_rejected`, `model_mismatch`, `model_not_allowed`, `gate_refused`.
- `AttemptOutcome` (one model call attempt, §3.3.8a): `settled`, `released`, `unknown`, `request_rejected`, `model_mismatch`.
- `CancellationReason` (a `cancelled` review): `client_request`. A cancelled review has no `failure` (§3.3.12); a call in flight at the cancel keeps its own `AttemptOutcome`.

#### 3.3.5 Idempotency and replay (answers M2)

The key is scoped to the client: the same key from two clients names two different requests. The body is compared after canonicalisation (JSON keys sorted, no insignificant whitespace, UTF-8). The order of the checks follows §3.3.13. The idempotency lookup comes **before** the admission checks (observability, spend state, scan, budget, queue), so a replay never fails because the queue is now full, a cap is now spent or observability is now unavailable. The client rate limit applies to replays too (step 4).

| Situation | Response |
|---|---|
| New key | Admission; `202 ReviewAccepted`, `Location` |
| Same key, same canonical body, any status | `200 ReviewAccepted` **with the current status**, `Location`; no new reservation, no new run, event `idempotency_replayed` |
| Same key, different canonical body | `409 idempotency_conflict`, event `idempotency_conflict` |
| Request refused before admission | The key stays unused; the caller may retry with it |
| Two identical submissions at once | One review: the admission transaction (`BEGIN IMMEDIATE`, unique key per client, A0017 invariant 4) lets one commit; the other reads the committed row and gets the replay `200` |
| Panel, context, bundle or catalogue changed or removed since admission | The replay returns the existing review, bound to the versions recorded at admission; the lookup comes before any validation against mutable configuration (§3.3.13), and the comparison is on the request body only |

The key expires 24 hours after its review reaches a final status (A0017 invariant 4). After expiry, the same key is a new request.

Acceptance (B5): a replay after the panel was removed from the bundle and the catalogue changed returns the existing review, with no new admission, reservation or model call.

#### 3.3.6 Cancellation and races (answers M3)

| State when `:cancel` arrives | Effect | HTTP |
|---|---|---|
| `queued` | Conditional update to `cancelled`; terminal event `review_cancelled` | `200` `Review` (`cancelled`) |
| `running` | `cancel_requested` set; the run stops at the next node boundary | `202` `Review` (`running`, `cancel_requested: true`); event `review_cancel_requested` |
| `running` with `cancel_requested` already set | No change | `202` |
| `cancelled`, `completed`, `failed` | No change | `200` `Review` with its final status (A0014: "a review already in a final state is returned unchanged (200)"); see Q6 |
| Another client's review, or absent | — | `404 not_found` |

Rules:
- The final status is written by **one conditional update** (`… WHERE status IN ('queued', 'running')`): the first committed final status wins, cancel or completion, and only the winner emits a terminal event. There is never a second terminal event.
- A cancel never starts a model call: the gate checks `cancel_requested` before every reservation.
- A cancel never releases a reservation in `DISPATCH_INTENT`. A call in flight is waited for up to its timeout; its row becomes `SETTLED` or `UNKNOWN` (A0017 invariant 2), and its cost is part of the cancelled review's spent cost.
- A cancel never overwrites a final result.

#### 3.3.6a Terminal state and terminal event delivery

The conditional update guarantees one terminal **state**. Delivery of the terminal **event** is a separate guarantee, kept with a small outbox in SQLite, with no broker:
- The finalisation transaction inserts the terminal event in an `outbox` table, with a stable `event_id` (the review id and the event name), in the same transaction as the final status.
- The emitter exports it and marks it delivered when the collector accepts the export.
- At start-up and periodically, undelivered rows are exported again. The event carries `event_id`, so a consumer deduplicates on it (a dashboard counts distinct `event_id`).
- The outbox holds terminal events only (`review_completed`, `review_failed`, `review_cancelled`); `review_refused` has no stored review and is emitted directly. Other events keep A0013's in-memory buffering and can be lost in a crash; this residual is recorded in the design document.

#### 3.3.7 Model catalogue and bundle (answers B3 and M5)

**Authority.** The bundle no longer holds prices, bounds or model limits.

| Data | Authority |
|---|---|
| Allowed models, reservation prices, verified input bounds, output limits, supported efforts, permitted fallback pairs | **Approved model catalogue**: server configuration, mounted read-only like the client file, versioned, owned by the owner, outside the bundle |
| Service daily cap, maximum panel cap | Server configuration |
| Panel composition, mandatory experts, quorum, verdict rule id, the model of each expert (chosen from the catalogue), effort, `max_tokens`, panel cap under the server maximum | Bundle |
| Prompts, contexts, canaries | Bundle (private) |

Invariants (they amend the wording of A0014 invariant 3, Q5):
1. The bundle cannot authorise a model, set or lower a reservation price, or weaken an input bound. It has no field to do so.
2. The server refuses to start, or refuses a reloaded catalogue, if a bundle model is absent from the catalogue, if an expert's `max_tokens` exceeds the catalogue's limit for its model, if an effort is not supported by its model, if a fallback pair is not permitted, or if a panel cap exceeds the server maximum.
3. **No paid model call without a verified input bound and an approved price.** A catalogue entry without `input_bound` is accepted only with `provider: fake` (tests, development); with the real provider, the server refuses to start **[DEPARTURE D6]**.
4. Every reservation records the catalogue version and its price version.
5. **Reload.** The bundle is loaded at start-up only in v1; the catalogue is reloaded like the client file. For a running review:

| Element | Rule |
|---|---|
| Panel composition, prompts, context, verdict rule, bundle version | Fixed at admission |
| Model authorisation | Checked again by the gate before each reservation; a model withdrawn since admission fails that expert with `model_not_allowed` |
| Prices and input bound | Those of the catalogue version in force when the gate reserves |
| Reservations already made | Never rewritten; each attempt keeps the catalogue version it was reserved with |

**Catalogue schema** (`api/schemas/model-catalogue.schema.json`): `catalogue_version`, `price_version`; `models[]` with `id`, `prices_usd_per_mtok` (decimal strings: `input`, `output`, `cache_write_5m`, `cache_write_1h`, `cache_read`), `input_bound` (`tokens_per_byte` decimal string, `overhead_tokens` integer 0–1,000,000, `source`, `verified_on` date), `max_output_tokens` (1–1,000,000), `efforts[]` (enum `low`, `medium`, `high`, `xhigh`, `max`), `fallbacks_permitted[]` (model ids). The design document gives the reservation formula from these fields.

**Bundle manifest schema** (`api/schemas/bundle.schema.json`), `additionalProperties: false` everywhere:
- `schema_version: 1`, `bundle_version`;
- `panels[]`: `id` (`[a-z0-9-]{1,32}`), `version` (integer ≥ 1), `review_types[]` (1–16 ids), `verdict_rule` (`a0014@1`), `quorum` (`"all"` or integer ≥ 1), `cost_cap_usd`, `experts[]` (1–16), `consolidator`;
- each **expert**: `id` (`[a-z0-9-]{1,32}`), `role` (≤ 200 characters), `model`, `effort`, `max_tokens` (integer ≥ 1), `prompt_file`, `mandatory` (boolean, default false), optional `fallback` (`model`, `effort`, `max_tokens`), a separate node behind its own gate (A0007 invariant 4);
- the **consolidator** (fully defined, all required): `model`, `effort`, `max_tokens`, `prompt_file`; optional `fallback` as for experts; it has no `id`, no `mandatory` and no `role` other than consolidation;
- `contexts[]`: `id`, `version`, `files[]` (1–256), `max_bytes` (≤ the server's context limit).

The manifest holds no canary. Each prompt file carries exactly one canary line in a fixed format. The loader extracts it, checks its format (at least 128 random bits) and checks that canaries are distinct across prompts. The catalog endpoints therefore read only the manifest, and never touch a canary.

**Two layers of validation.**

| Invariant | Schema | Loader (B1) |
|---|:---:|:---:|
| Types, formats, enums, numeric bounds, required fields | ✓ | |
| No additional properties | ✓ | |
| Consolidator fully defined | ✓ | ✓ |
| Ids unique per collection (panels, experts in a panel, contexts) | | ✓ |
| Expert, consolidator and fallback models in the catalogue | | ✓ |
| Fallback pair permitted by the catalogue | | ✓ |
| Quorum ≤ number of experts | | ✓ |
| `max_tokens` ≤ the catalogue's `max_output_tokens` | | ✓ |
| Effort supported by the model | | ✓ |
| Panel cap ≤ the server's maximum panel cap | | ✓ |
| Every file path relative, resolved with symbolic links inside the bundle root, a regular file | | ✓ |
| Exactly one well-formed canary per prompt file; canaries distinct | | ✓ |
| Context size ≤ `max_bytes` | | ✓ |

A refused bundle or catalogue emits `bundle_rejected` or `catalogue_rejected` with a code and the failed rule, never the value.

#### 3.3.8 Model-switch and spend controls (answers B2)

Three levels.

**Level 1, before the request is built (code, from B2).**
- An AST check refuses in `src/` the names listed in the design document: `fallbacks`, betas starting with `server-side-fallback-`, `BetaRefusalFallbackMiddleware`, `BetaFallbackState`, `with_retry`, `with_fallbacks`, `RetryPolicy` / `retry_policy=`, `ChatAnthropic` with `max_retries` other than `0`, and `with_structured_output` without `method="json_schema"`.
- The check also covers these names as keys of `model_kwargs` and as keyword arguments (fact 8).

**Level 2, on the final HTTP request (the egress transport, from B2).**

The `httpx` transport of `src/areopagus/egress/` already refuses unknown hosts (A0003 invariant 3). It also receives, for each attempt, the reservation the gate made: attempt id, model, `max_tokens`, price version. Every HTTP request is validated before any byte is sent, after LangChain and the SDK have built it, including a retry or a second request issued by any SDK middleware (fact 12). It is refused unless all of these hold:
- the host is the provider's API, with the Messages path and method;
- the JSON body has only keys from a **positive allow list** (`model`, `max_tokens`, `messages`, `system`, `output_config`, `thinking`, `metadata`, `stream`; the exact list is in the design document, checked against the pinned SDK in B2). `fallbacks`, `tools`, `tool_choice` and any unknown key are refused;
- `model` equals the reserved model, and `max_tokens` equals the reserved `max_tokens`;
- the `anthropic-beta` header holds only betas from an allow list, which is empty in v1;
- the attempt's ledger row is still `RESERVED`.

**Atomic dispatch.** After the checks, the transport performs `RESERVED → DISPATCH_INTENT` as one conditional update (`… WHERE attempt_id = ? AND state = 'RESERVED'`), committed before any byte is sent (A0017 invariant 2). Only the request whose update changed one row may send. Every other request for the attempt (a concurrent duplicate, an SDK retry, a middleware retry, a request after a timeout or after settlement) finds no `RESERVED` row and is refused without touching the ledger.

| Situation | Ledger |
|---|---|
| First request refused by a check, before any dispatch intent | `RESERVED → RELEASED` (certainly not sent); expert `request_rejected` |
| Duplicate request refused after the dispatch intent | No change to the attempt's row |
| Valid response to the first request | `DISPATCH_INTENT → SETTLED` |
| Usage of the first request never received | `DISPATCH_INTENT → UNKNOWN` |
| Attempt already `SETTLED`, `RELEASED` or `UNKNOWN` | No transition |

**Level 3, on the response (the model node, from B2).**
- The returned `model` must equal the reserved model.
- There must be no content block of type `fallback`, and `usage.iterations` must have no entry other than the single expected message (fact 11).
- The usage is read from the response.

**On a divergence at level 3:**
1. The expert fails `model_mismatch`.
2. The ledger row settles with `charged_usd` at the **higher** of the reservation and the cost computed from the actual usage at the actual model's catalogue price (§3.3.8a). If the actual model is not in the catalogue, or the usage is missing, the row becomes `UNKNOWN` with the full reservation held. A cost above the reservation is charged in full to the client and service daily spend, even beyond a cap, and emits `cap_overrun`.
3. The service enters the spend state `RECONCILIATION_REQUIRED`:
   - no new model call starts;
   - running reviews stop at their next gate with `spend_reconciliation_required`;
   - `POST /v1/reviews` answers `503 spend_reconciliation_required`;
   - reads stay available.
4. The owner clears the state through configuration, as the client file is handled (A0004 invariant 5: no HTTP path). The runbook (C1) records the reconciliation against the provider's usage report, and `reservation_reconciled` is emitted.

The state is stored, so it survives a restart. This is stricter than suspending only the affected model; v1 has one provider and tens of reviews a week, so the simpler rule is preferred.

Exit criteria added: B2 (levels 1 and 2; two concurrent requests for one attempt, a second request after a timeout of the first, a second request after settlement, a crash after `DISPATCH_INTENT` and before the response; in each case exactly one request reaches the fake provider and the first request's ledger state is unchanged by the duplicate; level 3 on the fake: a substituted model, a `fallback` block, an extra iteration) and B3 (settlement above the reservation, `cap_overrun`, `RECONCILIATION_REQUIRED` across a restart).

#### 3.3.8a Reserved, actual and charged amounts

Each attempt records four values, exposed per call in `Review.models[]` and summed in `Review.cost`:
- `reserved_usd`: the worst case reserved by the gate;
- `actual_usd`: the cost computed from the provider's usage at the catalogue price, or `null` when the usage is unknown;
- `charged_usd`: the amount held against the caps. It equals `actual_usd` on a normal settlement, the higher of the two on a `model_mismatch` (level 3), and `reserved_usd` when the usage is unknown;
- `reconciliation_status`: `not_needed`, `pending` or `reconciled`.

Dashboards show actual cost and charged amount separately, so a conservative charge is never reported as the provider's bill.

#### 3.3.9 Event names the ADRs leave open

Telemetry labels stay low-cardinality. The collector promotes only `service_name` and `event` to Loki labels (A2), and `review_id`, `client_id` and the other fields stay in the record body. No metric is labelled with a review id.

| Event | When | Fields | Source |
|---|---|---|---|
| `client_file_reloaded`, `client_file_refused` | A client file is applied or refused | `outcome`, client count, `code` | A0004 inv. 5 |
| `catalogue_reloaded`, `catalogue_rejected`, `bundle_rejected` | The catalogue or the bundle is applied or refused | `code`, failed rule | §3.3.7 |
| `store_unavailable` | Admissions stop (full volume, `record` failure, integrity check) | `code` | A0017 inv. 7 |
| `retention_purged` | A purge run ends | counts per class | A0017 inv. 5 |
| `backup_completed`, `backup_failed` | The daily backup ends | `duration_ms`, `code` | A0017 inv. 6 |
| `ledger_recovered` | Start-up recovery of the spend ledger | counts per transition | A0017 inv. 2 |
| `reservation_created`, `reservation_settled`, `reservation_released`, `reservation_unknown`, `reservation_reconciled` | Each ledger transition | `review_id`, `expert`, `model`, `cost_usd`, `code` | A0014 inv. 3, A0017 inv. 2 |
| `request_rejected` | Level 2 refuses a request | `expert`, `model`, rule | §3.3.8 |
| `model_mismatch`, `cap_overrun`, `spend_reconciliation_required` | §3.3.8 | `expert`, `model` (reserved), `cost_usd` | §3.3.8 |
| `idempotency_replayed`, `idempotency_conflict` | §3.3.5 | `client_id`, `review_id` | A0017 inv. 4 |
| `review_cancel_requested` | Cancel accepted for a `running` review | `review_id`, `client_id` | A0014 |
| `review_cancelled` | Terminal: the review reached `cancelled` | `review_id`, `client_id`, `duration_ms`, `cost_usd`, `outcome` | A0014; A0008 amended (Q3) |
| `review_degraded` | Quorum reached with at least one non-mandatory expert failed | `review_id`, failed count | A0014 decision table |
| `rate_limited` | A client rate limit refused a request | `client_id` | A0004 |

#### 3.3.10 Failure paths of the sentinel test (A0008 invariant 7)

The sentinel is in every caller-controlled field and in the fake provider's error bodies and outputs. The test forces each path below.

Requests and authentication:
1. Unknown property.
2. Unknown property whose **name** contains the sentinel.
3. Wrong type.
4. Each size limit.
5. Invalid path parameter.
6. Invalid query parameter.
7. Missing and invalid `Idempotency-Key`, and a key containing the sentinel.
8. Malformed, unknown and disabled key.
9. Missing scope.
10. Invalid expert selection naming the sentinel as an expert.
11. Invalid cursor holding the sentinel.

Admission:

12. Scan refusal of each category.
13. Each budget refusal.
14. Rate limit.
15. `queue_full`.
16. `observability_unavailable`, at admission and between calls.
17. `idempotency_conflict`.
18. Replay.

Model calls:

19. Provider 4xx and 5xx with the sentinel in the body.
20. Provider timeout.
21. `refusal` with the sentinel in `stop_details`.
22. Truncated output.
23. Invalid structured output quoting the sentinel.
24. Output screen rejection by canary.
25. Consolidator failure.
26. Each mapping defect.
27. `request_rejected`.
28. `model_mismatch`, `cap_overrun` and `spend_reconciliation_required`.

Store and engine:

29. Failure of `record`.
30. Failure of each ledger write and of reconciliation.
31. Failure in each non-model node.
32. Cancellation of a queued and of a running review.
33. Start-up recovery of `queued` and `running` reviews.

Configuration and process:

34. Client-file reload refused.
35. Bundle and catalogue load refused, with the sentinel in a prompt file and in a manifest value.
36. OTLP export failure.
37. An unhandled exception in a route.

Records:

38. Each record format of a review holding the sentinel, checked on the failure fields only (content tables hold content by design, A0017).
39. A record after content purge.

#### 3.3.11 Patterns, versions and parameters (carried obligation)

The design document holds:
- the FastAPI conditions (framing §4.1), and the handler and middleware pattern;
- the `log_event` and span helper signatures;
- the `ChatAnthropic` construction (`max_retries=0`, `http_client` from `egress/`, `method="json_schema"`);
- the egress transport's request allow list and attempt binding;
- the graph's state type and node list;
- the gate's reservation formula from the catalogue;
- the store's tables and transactions;
- configuration names and their defaults (timeouts, grace period, export interval, queue capacity, `max_concurrency`, retention, rate limits);
- the versions of fact 6, marked "to pin in B1/B2".

ADRs keep only decisions.

#### 3.3.12 Representations and lifecycle constraints (answers M6)

| Schema | Content |
|---|---|
| `ReviewAccepted` | `review_id`, `session_id`, current `status`, `created_at`, `links.self`, `estimate` |
| `ReviewSummary` | Listing fields: id, session id, `status`, `verdict` if any, `type`, `panel`, `reference.project`, cost, timestamps |
| `Review` | Full state: the summary, plus `cancel_requested`, versions, cost and usage, `models[]`, `failure` or result, `content_purged_at` |
| `Record` | The detailed record: findings, consolidation, blockers with original and consolidated severity, dismissals, the `experts_used` selection |
| `CommitteeSession` | The interoperability format (§3.3.12a) |
| `Estimate` | Cost range, catalogue and price versions, input bound used, panel and context versions |
| `Problem` | §3.3.4 |

`Review` and `ReviewSummary` use `oneOf` with a discriminator on `status`:

| `status` | `verdict` | `failure` | `cancel_requested` |
|---|---|---|---|
| `queued` | forbidden | forbidden | false |
| `running` | forbidden | forbidden | true or false |
| `completed` | required | forbidden | absent |
| `failed` | forbidden | required (`code`) | absent |
| `cancelled` | forbidden | forbidden | absent |

**After content purge** (A0017 invariant 5):
- `Review` and `Record` (JSON) keep the verdict, the blocker counts and categories, costs, versions and metrics. They drop the artifact, title, question, findings text, consolidation text and blocker titles, and set `content_purged_at`.
- `committee-session` and `markdown` need the text, so they answer `410 content_purged`.

#### 3.3.12a The `committee-session` export

A JSON Schema in `api/openapi.yaml` (`components.schemas.CommitteeSession`), the mapping of framing §4.5.

Top-level fields:
- `session_id`, `timestamp`, `question`, `session_type`, `issue_ref`;
- `experts_used`, `expert_versions`, `model`, `finops`;
- `advisory_only: true`, `human_review_required: true`;
- `engine: "areopagus"`, `export_version: 1`.

`expert_opinions[]` has `expert_id`, `score`, `confidence`, `key_findings`, `evidence_refs`, `risks`, `recommendations`.

`verdict` has `status`, `code`, `reason`, `consensus_strength`, `areas_of_agreement`, `areas_of_dissent`, `for`, `against`, `blockers`, `recommendations`.

Fields that only today's engine produces (retrieval statistics, dual-model markers) are present with explicit empty values, never invented (A0014 invariant 8). The design document gives the mapping field by field from the `Record`, and names its consumers: the governance tooling's meeting logging (Epic D) and, indirectly, the verdict line checked by G3, written by the owner.

#### 3.3.13 HTTP headers, precedence and pagination (answers M8)

**Authentication header.** `Authorization: Bearer areo_<client>_<secret>`. A `401` carries `WWW-Authenticate: Bearer realm="areopagus"`, without `error_description`.

**Headers.**
- `Allow` on every `405`.
- `Retry-After` (seconds) on `429` and `503` when the delay is known.
- `Location: /v1/reviews/{review_id}` on `202` and on the replay `200`.
- `Cache-Control: no-store` on every `/v1/*` response.
- `Content-Type: application/problem+json` on every error.
- `X-Request-Id` on every response, equal to the problem's `request_id`.

**Order of checks** on `POST /v1/reviews`; the first failure answers:
1. Authentication (401).
2. Route and method (404, 405).
3. Scope (403).
4. Rate limit (429 `rate_limited`).
5. Media type (415).
6. Body size (413).
7. `Idempotency-Key` presence and form (400).
8. Structural validation against the contract only, independent of the bundle and the catalogue: schema, field limits, `experts` without duplicates (400, 413); then canonicalisation.
9. Idempotency lookup (replay 200, or 409).
10. Validation against mutable configuration: panel, context, type, expert selection (400).
11. Observability state (503).
12. Spend state (503 `spend_reconciliation_required`).
13. Pre-flight scan (422).
14. Estimate against the four caps (422, 429, 503).
15. Atomic admission in one `BEGIN IMMEDIATE` transaction: the key is checked again first (a concurrent identical request that committed meanwhile gives the replay `200`, a different body gives 409), then capacity (503 `queue_full`), then the key insert and the review creation (A0017 invariant 4).
16. `202`.

The idempotency lookup comes after structural validation and canonicalisation, and before any validation against mutable panel, context, bundle or catalogue configuration. A replay of an admitted request is independent of later configuration changes.

Other endpoints apply steps 1–8 and 10 that concern them. The middleware enforces steps 1–4, before routing (A0004 invariant 3). Step 2 comes after step 1 on purpose: an unauthenticated caller learns nothing about which paths exist.

**Pagination.** Keyset on (`created_at` descending, `review_id`).
- The cursor is opaque. It is bound to the client and to the filters, and is valid for 24 hours.
- A cursor reused with other filters, by another client, or after expiry is `400 invalid_cursor`.
- Pages are stable under concurrent inserts: a new review never shifts a page already served.
- `limit` 1–100, default 20. `next_cursor` is absent on the last page.

#### 3.3.14 Corrections to `COMMITTEE_CONTEXT.md` (v8)

| Place in v7 | Inconsistency | Correction |
|---|---|---|
| Line 210, H4 | "a failed consolidator: the review is `failed`" | Aligned on A0014: if the consolidator fails, an established expert blocker or a `manipulation_attempt` still gives `REJECTED`; otherwise `failed` |
| Line 192, compromised key | "revocation by Secret update and rollout" | Aligned on A0004 invariant 5: the client file is reloaded without restart, with no rollout |
| Line 191, spending | Three caps listed | The four caps of A0014: request, panel, client daily and service daily |

v8 also records the A0008 and A0014 amendments, the approved model catalogue, and the expert-selection rule.

## 4. ADR check

- **Changed ADRs** (owner decisions Q3 and Q5, each with an amendment note and the G4 companions):
  - A0008 invariant 3: `review_cancelled` is added to the terminal events.
  - A0014 invariant 3: "the panel's price table" becomes "the approved model catalogue's prices", and a sentence is added: "No paid model call without a verified input bound and an approved price."
- **ADRs that apply**:

| ADR | How it is respected |
|---|---|
| A0002 | One provider; §3.3.8 |
| A0003 | Health endpoints internal; generated docs off; egress transport |
| A0004 | Scopes; middleware errors; `404` for others' reviews; no HTTP path for keys or reconciliation |
| A0005 | Catalog without prompts; canaries outside the manifest; models authorised by the catalogue |
| A0007 | Strict schemas; banned names; positive allow list; model-switch control; no silent default |
| A0008 | No content in errors, including property names; sentinel paths |
| A0009 | `example.invalid` |
| A0011 | `reference` labels opaque |
| A0013 | `503 observability_unavailable`; `readyz` |
| A0014 | Lifecycle; decision table; cancel; export; four caps; money as decimal strings; panel quorum unchanged by the selection |
| A0015 | Scan categories; size limits before the scan |
| A0016 | Native structured output; no tools |
| A0017 | Idempotency; ledger transitions; `store_unavailable`; events |

Where the framing differs from an ADR, the ADR prevails (D1, D2).

## 5. Dependencies

None. The one-shot validations of §7 run validators through `uvx` with exact versions, outside the project environment; nothing is added to the repository.

## 6. Risks and rollback

| # | Risk | Mitigation |
|---|---|---|
| R1 | The contract fixes a behaviour that a pinned library cannot do (middleware order, `:cancel` path, concurrency, transport hook) | Each one is in "Could not verify" with an owner Story and a stop rule; a change goes through the committee and, where an ADR states it, an ADR amendment |
| R2 | The `committee-session` mapping misses a field the consumer reads | Mapping field by field from framing §4.5; consumer tests in Epic D; `export_version: 1` |
| R3 | A model-switch mechanism appears in a later SDK | The positive allow list and the one-request-per-attempt rule at the egress transport (level 2) do not depend on knowing its name; level 3 still catches a substitution by the provider |
| R4 | A bundle or a catalogue is wrong and passes the schema | Two layers of validation (§3.3.7); prices and bounds only in the owner's catalogue; Areopagus never reviews a change to its bundle schema with a bundle built from that change (A0012 invariant 7) |
| R5 | A private value slips into an example | Synthetic examples only, `example.invalid`; forbidden-strings hook and `secrets_scan` |
| R6 | `RECONCILIATION_REQUIRED` stops the service on a false positive | The state has one cause (a level-3 divergence) and is cleared by the owner's configuration; the event is on the dashboard; acceptable at the expected volume |

**Rollback.** Revert the PR; nothing runs from these files before B1.

## 7. Test plan

1. **Committed tests**: none in A3. The contract is tested against the server from B1 (framing §4.1 condition 5); the schemas against the synthetic bundle and catalogue from B1; the export by a contract test from B5.
2. **One-shot proofs, recorded in the PR** with the exact commands and validator versions (`uvx --from <tool>==<version> …`):

| # | Input | Expected |
|---|---|---|
| P1 | `api/openapi.yaml` (OpenAPI 3.1.2 document validation) | PASS |
| P2 | A copy with an internal `$ref` to a missing component | FAIL |
| P3 | A copy where `paths` is an array | FAIL |
| P4 | A copy where an operation's `responses` is an array instead of a Responses Object | FAIL |
| P5 | Synthetic `ReviewRequest` instance, valid, validated against the schema extracted from the contract | PASS |
| P6 | The same with an extra property; with a wrong type; with `experts` holding a duplicate | FAIL each |
| P7 | Synthetic `Review` instances for each status of §3.3.12 | PASS each |
| P8 | `Review` with `status: completed` and no `verdict`; `status: queued` with a `verdict`; an unknown `status` | FAIL each |
| P9 | Synthetic `Problem` instances for three codes | PASS; with `detail` holding free text: FAIL (`detail` not allowed) |
| P10 | Synthetic `CommitteeSession` | PASS; without `engine`: FAIL |
| P11 | Both JSON Schemas against the 2020-12 meta-schema | PASS |
| P12 | Synthetic bundle manifest and catalogue | PASS |
| P13 | Bundle with an extra field; consolidator without `prompt_file`; `effort` outside the enum; a price field in the manifest | FAIL each |
| P14 | Catalogue entry with a price as a JSON number; `max_output_tokens` 0 | FAIL each |
| P15 | Areopagus contract lint (a short script run in the PR, not committed): every operation declares a success response and its applicable error responses with `application/problem+json`; every `402` absent; every money field typed `MoneyAmount` or `PositiveMoneyAmount` | PASS; a copy with an operation without an error response: FAIL |

`responses` is not marked REQUIRED in the Operation Object of OpenAPI 3.1.2, so its absence is a lint rule of Areopagus (P15), not a document validation error (session `89f7ce1c`, M4). The semantic invariants of §3.3.7 (uniqueness, catalogue membership, path confinement, canaries) are loader rules, tested from B1. They are not claimed here.

3. A search shows no host, key or private string in the new files; forbidden-strings hook and `secrets_scan` pass.

No test calls the real model API or needs a real key.

## 8. Success criteria

- The four documents exist, consistent with each other and with the ADRs; every open name of the ADRs is fixed (§3.3.9) and `observability/README.md` lists them.
- Every item of the A3 session prompt is covered:
  - endpoints and scopes with `reviews:cancel`;
  - `problem+json` codes;
  - `Idempotency-Key`;
  - the lifecycle, and the A0014 decision table, reproduced in the design document with one test id per row for B3;
  - the export schema and the bundle schema;
  - the open event names and the sentinel paths;
  - the banned provider parameters.
- Every finding of session `9effab85` has its correction and acceptance criterion met (§12).
- The one-shot proofs of §7 pass and are recorded.
- The carried obligation is met.

**Sensitive paths**: yes, `api/` and `documentation/process/COMMITTEE_CONTEXT.md`. The PR needs a committee `pr_review` and the `committee_review` evidence block (G5). `api/` and `documentation/adr/` are also `code` paths: the PR references this plan (G3).

## 9. Questions for the owner

| # | Question | Recommendation |
|---|---|---|
| Q1 | OpenAPI version | **3.1.2** (validated by `9effab85`). If the B1 tooling does not accept 3.1.2, the file declares 3.1.1, with no change of content |
| Q2 | A key reused with a different body: `409` or `422` | **409** (validated by `9effab85`), as A0017 decides |
| Q3 | Amend A0008 to add `review_cancelled` | **Yes** (validated by `9effab85`) |
| Q4 | The allowed model list in server configuration | **Yes** (validated by `9effab85`), extended to prices, bounds and limits in an approved catalogue (§3.3.7) |
| Q5 | (validated by `89f7ce1c`) Amend the wording of A0014 invariant 3 ("the panel's price table" → "the approved model catalogue"), and add "no paid call without a verified input bound and an approved price" | **Yes**, so that the ADR matches B3's correction and no reader takes the bundle for the price authority |
| Q6 | (validated by `89f7ce1c`) `:cancel` on a `completed` or `failed` review: `200` unchanged (A0014, decided) or `409 review_already_terminal` (session `9effab85`, M3)? | **Keep 200**, as A0014 decides. The body shows the final status, so the caller sees that nothing was cancelled. A cancel that races a completion then gets the same answer whichever wins, and a retried cancel stays idempotent. `409` would need an amendment of A0014 |
| Q7 | (validated by `89f7ce1c`) On a model divergence, stop all model calls (`RECONCILIATION_REQUIRED`) or only the affected model? | **All calls**: one provider, low volume, simpler to reason about (§3.3.8) |

## 10. Departures

| # | Departure | Where |
|---|---|---|
| D1 | Cancel is `POST /v1/reviews/{review_id}:cancel` with scope `reviews:cancel` (A0014, A0004), not framing §4.2's `/cancel` with `reviews:create`. The ADRs prevail | §3.3.1 |
| D2 | No `refused` status (framing §3): a refused request creates no review and consumes no idempotency key; the event `review_refused` stays (A0008). The ADR lifecycle (A0014) prevails | §3.3.2 |
| D3 | `409` for a key reused with a different body departs from the IETF draft's `422` (fact 17), as A0017 decides | §3.3.5 |
| D4 | `POST /v1/estimates` computes the range locally from the catalogue's input bound and prices, with no call to the provider's token-counting endpoint (framing §4.2 says "counts tokens"): no outbound call before the scan (A0015 invariant 1) and none while observability is unavailable (A0013) | §3.3.1 |
| D5 | Prices, bounds and the allowed list live in the approved model catalogue, not in the bundle (framing §6.1 and the A3 session prompt placed prices in the bundle); A0014 invariant 3 amended (Q5) | §3.3.7 |
| D6 | No paid call without a verified input bound. A0014 invariant 3 allowed a model without one in a panel whose cap is "documented as an estimate"; this plan removes that option, so an unverified model can run only against the fake provider | §3.3.7 |

## 11. Question for the committee

1. Does the order of checks of §3.3.13 (structural validation, then idempotency lookup, then validation against mutable configuration, then the key checked again inside the admission transaction before capacity) close B1 of `89f7ce1c`?
2. Does the atomic, conditional `RESERVED → DISPATCH_INTENT` of §3.3.8, with duplicates refused without touching the ledger, close B2 of `89f7ce1c`?
3. Do §3.3.3 (money types, rounding), §3.3.8a (four amounts), §3.3.7 (reload), §3.3.4 (enums), §3.3.6a (outbox) and §7 (P4, P15) answer M1–M6 of `89f7ce1c`?

## 12. Traceability of session `9effab85`

| Finding | Correction | Acceptance criterion |
|---|---|---|
| B1 Expert selection | §3.3.3: selection narrows only; no duplicates, panel experts only, all mandatory, at least the quorum; `"all"` means the whole panel; `400 invalid_expert_selection`; the verdict reads the panel's quorum | The contract has the error code and the selection rules; the design document has the rule and a decision-table row "invalid selection: refused before admission"; P6 rejects a duplicate |
| B2 Model switch and spend | §3.3.8: three levels; the transport validates the final request against a positive allow list and one request per attempt before `DISPATCH_INTENT`; settlement at the higher of reservation and actual cost; `cap_overrun`; `RECONCILIATION_REQUIRED` | The design document has the allow list, the attempt binding, the settlement rule and the spend state; B2 and B3 exit criteria list the scenarios of §3.3.8 |
| B3 Bundle authority | §3.3.7: approved model catalogue in server configuration; the bundle has no price, bound or limit; no paid call without a verified bound; A0014 amendment (Q5) | The catalogue schema exists and the bundle schema has no price field (P13); the A0014 amendment is in the PR |
| M1 HTTP 402 | §3.3.4: `422 request_budget_exceeded`, `422 panel_budget_exceeded`, `429 client_budget_exceeded`, `503 service_budget_exceeded`, with `Retry-After` | No 402 in the contract |
| M2 Idempotency | §3.3.5: replay `200` with the current status and `Location`; client scope; replay before admission checks; concurrent submissions; changed versions | The contract's `POST /v1/reviews` has `202` and `200` with `Location`; the design document has the table |
| M3 Cancellation | §3.3.6: table by state; `202` for running; one conditional update; one terminal event; no release of `DISPATCH_INTENT`; no new call; `200` for final states kept (Q6) | The contract has `200` and `202`; the design document has the table and the rules |
| M4 OpenAPI negative test | §7: document validation and instance validation separated, P1–P14 | The PR records P1–P14 with commands and versions |
| M5 Bundle invariants | §3.3.7: consolidator fully defined; numeric bounds; two-layer table; path resolution with symbolic links; canaries in prompt files | The schemas and the design document's loader table match §3.3.7; P13 and P14 pass |
| M6 Representations | §3.3.12: seven schemas; `oneOf` on `status`; behaviour after purge; `410 content_purged` | P7 and P8 pass |
| M7 Events and sentinel | §3.3.9 and §3.3.10: reservation, idempotency, degraded, rejected-configuration events; low-cardinality labels; six new sentinel paths; `field` never from the input | `observability/README.md` lists the events; the design document lists the 39 paths |
| M8 HTTP requirements | §3.3.13: `WWW-Authenticate`, `Allow`, `Retry-After`, `Location`, `Cache-Control: no-store`, the order of checks, `reviews:read_all`, the cursor | The contract declares the headers per response; the design document has the order and the cursor rules |
| Context inconsistencies | §3.3.14: H4, revocation, four caps | `COMMITTEE_CONTEXT.md` v8 in the PR |
| Q1–Q4 | Validated; Q4 extended | §9 |

**Session `89f7ce1c`:**

| Finding | Correction | Acceptance criterion |
|---|---|---|
| B1 Order of checks against replay | §3.3.13: structural validation (8), lookup (9), mutable configuration (10); key checked again in the admission transaction before capacity (15); §3.3.5 row and acceptance | The design document has the order and the sentence of §3.3.13; B5 replays after a panel removal and a catalogue change with no new admission, reservation or call |
| B2 Duplicate request and reservation | §3.3.8: atomic conditional `RESERVED → DISPATCH_INTENT`; only that request sends; duplicates refused without touching the ledger; transition table | The design document has the table; B2 exit criteria list the four duplicate scenarios with one request at the fake provider |
| M1 Zero amounts, rounding | §3.3.3: `MoneyAmount` ≥ 0 and `PositiveMoneyAmount` > 0; `ROUND_CEILING` to 0.000001 | The contract uses both types (P15) |
| M2 Actual versus charged | §3.3.8a: `reserved_usd`, `actual_usd` (nullable), `charged_usd`, `reconciliation_status` | `Review.models[]` and `Review.cost` declare the four fields |
| M3 Catalogue reload | §3.3.7 invariant 5: fixed at admission versus checked per reservation; attempts keep their catalogue version | The design document has the table |
| M4 P4 | §7: P4 on a `responses` array; P15 lint for declared responses | P4 and P15 recorded in the PR |
| M5 Consolidator, code enums | §3.3.3 rule 5; §3.3.4 four enums, no failure on a cancelled review | The contract declares the four enums |
| M6 Terminal event delivery | §3.3.6a: outbox in SQLite with a stable `event_id`, re-export at start-up, deduplication; residual for non-terminal events | The design document has the outbox and the residual; a B3 test crashes after the final commit and before export and finds the event exported once at restart |

---

## Verdict

**Verdict**: `PASSED` · **Date**: 2026-12-23 · **Committee session**: `e1075af4` · **Meeting**: not recorded

**Blockers**: None. Both blockers of session `89f7ce1c` are closed: B1, the idempotency lookup precedes validation against mutable configuration and is repeated in the admission transaction before the capacity check; B2, the dispatch intent is atomic and conditional, and a refused duplicate request preserves the original attempt's financial state. M1–M6 are accepted; recommendations Q1–Q7 remain endorsed.

Non-blocking observations, to apply in the A3 deliverables without a further plan revision:
- O1: distinguish deactivating a model (`enabled: false` in the catalogue, no new reservation, kept for history and cost) from removing it, which stays refused while an active bundle references it.
- O2: `Review.cost.actual_usd` is `null` whenever one attempt has unresolved usage; `charged_usd` always includes the full amount held; `reconciliation_status` is aggregated by priority, not summed.
- O3: test outbox redelivery after the collector accepted the event and before the delivery mark was persisted: same `event_id`, one logical event.
- O4: `PositiveMoneyAmount` excludes every representation of zero; P15 checks `"0"`, `"0.000000"`, `"0.000001"`, `"0.84"`, `"-1"` and the number `0.84` against both types.
- A crash after `DISPATCH_INTENT` and before the network send can leave zero provider requests: the invariant is at most one request per attempt, exactly one once the send has started.

Sessions: `9effab85` (revision 1, `REJECTED`), `89f7ce1c` (revision 2, `REJECTED`), `e1075af4` (revision 3, `PASSED`), all manual.

**Owner decision**: Accepted 2026-12-23: proceed with the A3 deliverables; O1–O4 and the at-most-one-request precision applied in them. The three sessions are manual and are not logged as meetings (owner decision).

**Waiver**: None.
