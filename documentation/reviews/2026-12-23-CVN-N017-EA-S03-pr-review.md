# PR review — `CVN-N017-EA-S03` — PR #11 — design document, API contract and schemas

**Story**: `CVN-N017-EA-S03` · **PR**: #11 · **Plan**: `documentation/reviews/2026-12-23-CVN-N017-EA-S03-design-api-contract-plan.md` (revision 3, `PASSED`, session `e1075af4`) · **Date**: 2026-12-23
**Reviewed base**: `dfdc4d75eee151dfd0b2309904d3ba04e77aeaff` · **Reviewed content tree**: `0b2447140f5c06b45b64696d10612df1efd42e3f` · **Revision**: 2. The revision 2 corrections are committed after the review, and that commit has exactly this tree: `git rev-parse <commit>^{tree}` gives it, so the content reviewed here is bound without a commit SHA. The commit that adds this dossier follows, with no other change, and is the reviewed head of the evidence block. It is the PR head commit, not the synthetic merge commit.

> **History.**
> - Revision 1 (content head `cbe26a9`, dossier digest `591e462e…`): `REJECTED`, manual committee session `10ef2359`, no meeting recorded. Blockers:
>   - B1: `CommitteeSession` and `ModelCall` could not represent every `completed` outcome of A0014. An established blocker followed by a consolidator timeout gives `REJECTED` with no returned model and no known usage.
>   - B2: the reservation formula left `cache_read` out of the highest input price, although the catalogue allows it to be the highest.
>
>   Corrections M1 to M5 and two recommendations: complete the decision table, and make the reference check permanent in B1. The O1–O4 observations and the at-most-one-request invariant were validated, and so were the amendments, `COMMITTEE_CONTEXT.md` v8, and P15 covering P2 for A3.
> - Revision 2: focused corrections in the content tree above, traced in §3a. The plan and its verdict (`e1075af4`) are unchanged.

> Self-contained and public (A0012 invariant 4). The text above `## Verdict` is digested into the `committee_review` evidence block (`dossier_sha256`). After the review, only the verdict block may change. Any other change, a new commit, a merge from the base branch or a rebase invalidates the evidence and needs a new review.

## 1. What changed

This PR adds documents only: no application code, no dependency, no workflow, no script. It delivers the plan approved by session `e1075af4` and fixes the patterns, parameters and names that the ADRs leave open, for Epic B to implement.

- **Design document** (`documentation/design/areopagus.md`, new). Its sections:
  - §2, the HTTP layer:
    - the FastAPI conditions;
    - authentication and scopes;
    - the order of checks: authentication, route, scope, rate limit, media type, size, `Idempotency-Key`, structural validation, idempotency lookup, validation against mutable configuration, observability, spend state, scan, estimate against the caps, atomic admission with the key checked again before capacity;
    - headers, `problem+json` errors and pagination.
  - §3, requests:
    - body limits;
    - expert selection: it only narrows the set that runs, with no duplicate, panel experts only, every mandatory expert and at least the quorum;
    - idempotency: a replay gives `200`, the same key with another body gives `409`, and a refused request consumes no key;
    - estimates, computed locally.
  - §4, the lifecycle:
    - states;
    - cancellation: `200` for a queued review, `202` with `cancel_requested` for a running one, `200` unchanged for a final one, `404` for a review of another client;
    - the SQLite outbox of terminal events, with `event_id` = `<review_id>:<event>`, delivered at least once;
    - start-up recovery.
  - §5: the verdict decision table, V01–V13, one test id per row.
  - §6, money:
    - the decimal-string types `MoneyAmount` and `PositiveMoneyAmount`, rounded with `ROUND_CEILING` to 1e-6;
    - the four caps and the reservation formula;
    - reserved, actual and charged amounts and the reconciliation status, with their aggregation;
    - the global spend state `RECONCILIATION_REQUIRED`.
  - §7, model calls:
    - `ChatAnthropic` with `method="json_schema"` and `max_retries=0`;
    - level 1, names banned in code;
    - level 2, the egress transport checks the final HTTP request against an allow list of keys and an empty beta list, then makes the atomic conditional `RESERVED → DISPATCH_INTENT`; at most one provider request per attempt;
    - level 3, the returned model and usage are checked: `model_mismatch`, `cap_overrun`;
    - refusals.
  - §8, the catalogue and the bundle:
    - the approved model catalogue holds the prices, input bounds, limits, efforts, permitted fallbacks and `enabled`; the bundle holds composition only;
    - disabling a model is distinct from removing it;
    - reload rules, the loader invariants and the canary line.
  - §9: the event names and the sentinel paths S01–S39.
  - §10 to §14: the store, the configuration defaults, the versions to pin, the `committee-session` mapping, and the open items with their stop rules.
- **Contract** (`api/openapi.yaml`, new, OpenAPI 3.1.2, written by hand). Paths:
  - `/v1/reviews` (POST, GET), `/v1/reviews/{review_id}`, `/v1/reviews/{review_id}:cancel`, `/v1/reviews/{review_id}/record`;
  - `/v1/estimates`, `/v1/panels`, `/v1/panels/{panel_id}`, `/v1/contexts`;
  - `/healthz` and `/readyz`, both `x-internal`.

  Every error is `application/problem+json`, and no `402` exists. The `Problem` schema has no `detail` field. `Review` and `ReviewSummary` constrain the fields allowed for each status with `oneOf`. Money is typed with `MoneyAmount` and `PositiveMoneyAmount`, and the money objects are closed with `unevaluatedProperties: false`.
- **Schemas** (JSON Schema 2020-12, new):
  - `api/schemas/bundle.schema.json` covers composition only: panels, experts, consolidator, contexts, prompt files with confined relative paths, and efforts from an enum. It has no price field.
  - `api/schemas/model-catalogue.schema.json` covers prices as decimal strings, input bounds, output limits, efforts, permitted fallbacks and `enabled`.
- **ADR amendments**, decided by the owner on the plan:
  - A0008 invariant 3 adds `review_cancelled` to the terminal events (Q3).
  - A0014 invariant 3: prices and input bounds come from the approved model catalogue, and no paid call runs without a verified input bound and an approved price. This removes the "documented as an estimate" option (Q5, D6).
  - Each amendment carries a History note, and `documentation/adr/index.md` records both.
- **`COMMITTEE_CONTEXT.md` v8**:
  - the A0005, A0008 and A0014 rows are updated;
  - three v7 inconsistencies are corrected: H4 is aligned on A0014; key revocation is by client-file reload, without rollout (A0004 invariant 5); the four caps are listed;
  - the source line and the Epic A row are updated.
- **`observability/README.md`**: the event names that the ADRs left open, each with its fields and source; `review_cancelled` among the terminal events, with `event_id`; the rule that only `service_name` and `event` become Loki labels.
- **Revision 2 corrections** (session `10ef2359`), detailed in §3a:
  - nullable consolidator model and usage, and the aggregation of token counts (B1);
  - `cache_read` in the reservation price (B2);
  - `cancellation_reason` required for `cancelled` (M1);
  - V14–V19 in the decision table (M2);
  - the export mapped field by field from the persisted `Record`, with the new `verdict_reason` (M3);
  - post-purge constraints (M4);
  - `attempt_id` (M5);
  - the B1 carried obligation for permanent contract checks.
- **Plan dossier**: revision 3 with its verdict block. It was already reviewed (`e1075af4`) and is not repeated in §6.

## 2. Sensitive paths touched

Paths of `.github/guardrails/policy.toml` `[paths.sensitive]` changed by this PR:

| Path | Why sensitive | Controls it carries |
|---|---|---|
| `api/openapi.yaml`, `api/schemas/bundle.schema.json`, `api/schemas/model-catalogue.schema.json` (prefix `api/`) | The public contract and the schemas that the loader and the gate enforce | Authentication on every operation except `x-internal` probes (A0004); scopes per operation; no prompt, context or panel content in any response (A0005); error codes without free-text `detail`; caps and the absence of `402` (A0014); the bundle cannot carry prices; the catalogue is the price and bound authority |
| `documentation/process/COMMITTEE_CONTEXT.md` (file) | The context the committee reviews against | The ADR summary rows and the threat table: the four caps, key revocation, the H4 consolidator rule |

`api/` and `documentation/adr/` are also `code` paths (G3). The PR body references the plan, whose verdict is `PASSED`.

No control is weakened. A0014 invariant 3 is made stricter, and A0008 invariant 3 adds one terminal event and removes none.

## 3. Conformance to the plan

| Plan item | Where in the diff | Status |
|---|---|---|
| §3.2: design document | `documentation/design/areopagus.md` | done |
| §3.2: contract | `api/openapi.yaml` | done |
| §3.2: bundle schema, catalogue schema | `api/schemas/*.json` | done |
| §3.2: observability events (§3.3.9) | `observability/README.md`; design §9.1 | done |
| §3.3.1: endpoints and scopes, `:cancel` with `reviews:cancel` (D1) | `api/openapi.yaml` paths; design §2.2 | done |
| §3.3.2: lifecycle without `refused` (D2) | design §4.1; `Review` status enum | done |
| §3.3.3: limits and expert selection, `invalid_expert_selection` with a `reason` | design §3.1–3.2; `ReviewRequest`, `ProblemCode` | done |
| §3.3.4: error codes; budget codes `422`, `429`, `503`; `410 content_purged` | `components/responses`; design §2.5 | done |
| §3.3.5: idempotency and replay, `409` (D3) | design §2.3, §3.3 | done |
| §3.3.6, §3.3.6a: cancellation, races, conditional final update, outbox | design §4.2–4.3 | done |
| §3.3.7: catalogue authority and reload (D5, D6) | design §8; `model-catalogue.schema.json` | done |
| §3.3.8: levels 1–3, atomic dispatch intent | design §7 | done |
| §3.3.8a: four amounts | design §6.4; `Cost`, `ModelCall` | done |
| §3.3.10: sentinel paths | design §9.2 (S01–S39) | done |
| §3.3.11: versions, patterns, parameters | design §12 | done |
| §3.3.12, §3.3.12a: status constraints, `committee-session` export | `Review` `oneOf`; `CommitteeSession`; design §13 | done |
| §3.3.13: headers, precedence, pagination | design §2.3–2.6; `components/headers` | done |
| §3.3.14: `COMMITTEE_CONTEXT.md` v8 | `documentation/process/COMMITTEE_CONTEXT.md` | done |
| Q3, Q5: ADR amendments | A0008, A0014, `documentation/adr/index.md` | done |
| O1: disabling versus removing a model | design §8.2; catalogue `enabled` | done |
| O2: `actual_usd` null if any attempt is unknown; aggregation of the status by priority | design §6.4; `Cost` | done |
| O3: outbox redelivery with the same `event_id` | design §4.3 (B3 test) | done |
| O4: `PositiveMoneyAmount` excludes every representation of zero | `not` on the three files; P15 money table | done |
| At most one request per attempt | design §7.3 (invariant and B2 tests) | done |
| §7: one-shot proofs P1–P15 | §4 below | done, with the P2 finding |

## 3a. Corrections of revision 2 (session `10ef2359`)

| Finding | Correction | Where | Control |
|---|---|---|---|
| B1: a `completed` review that the decision table allows may not be exportable | `CommitteeSession.model` is nullable: the model returned for the consolidator's last attempt, or `null` when no provider response was received, never the requested model. `ModelCall.usage` and `Cost.usage` are nullable: a review's usage is the sum when every attempt's usage is known, and `null` otherwise, like `actual_usd`. The `finops` token counts are `null` when `review.cost.usage` is. Every `completed` row of §5 must produce a valid `Review`, `Record` and export, and each row's B3 test validates all three | `api/openapi.yaml` `CommitteeSession`, `ModelCall`, `Cost`, `TokenCount`; design §5, §6.4, §13 | P16a–P16h |
| B2: `cache_read` was missing from the highest input price | `max_input_price = max(input, cache_write_5m, cache_write_1h, cache_read)`. The catalogue schema says that no order between prices is assumed. The B3 property: `reserved_usd ≥ actual_usd` for every catalogue the schema accepts and every usage within the bounds. The design records the regression example | design §6.3; `model-catalogue.schema.json` `Prices` | P17a–P17d |
| M1: `cancellation_reason` not required | Required by `CancelledConstraint`, and declared in `ReviewSummary` as well | `api/openapi.yaml`; design §4.1 | P18a–P18c |
| M2: incomplete decision table | V14 nominal `PASSED`; V15 consolidated blocker; V16 `insufficient_evidence`; V17 mapping defect without a blocker; V18 mapping defect on a blocker; V19 `blocker_unmapped`. They make explicit outcomes of A0014's rule; the ADR is unchanged | design §5 | B3 table-driven tests |
| M3: export fields absent from `Record` | The export is a deterministic function of the persisted `Record` only. The table gives, for each field, its source, its transformation and its value when unavailable (`null` or `[]`). A field with no source today gets one only through a later change of `api/openapi.yaml`. `verdict.reason` comes from a new `Review.verdict_reason` (`VerdictReason` enum): the first condition, in the rule's order, that decided the verdict. It is required for `completed` and forbidden otherwise | design §5, §13; `api/openapi.yaml` `VerdictReason`, `Review`, `ReviewSummary`, constraints, `CommitteeSession.verdict` | P16f, P16g, P20a–P20c |
| M4: purge not constrained | `Record` with `content_purged_at`: no `artifact`, no `question`, no `assessment`, no item `title` or `detail`, no `summary` or `disagreements`, no dismissal `reason`. Its review is also marked purged, and the converse holds. A purged `Review` has no blocker `title` or `rationale` (`PurgedText`). S39 covers every depth | `api/openapi.yaml` `Record`, `Review`, `PurgedText`; design §9.2, §10 | P19a–P19k |
| M5: attempt traceability | `ModelCall.attempt_id` (UUID of the ledger row), required. The reservation events carry `attempt_id` | `api/openapi.yaml`; design §6.4, §9.1; `observability/README.md` | P16a, P16b |
| Recommendation: permanent contract checks | B1 carried obligation: structural validation, resolution of every internal `$ref`, synthetic instances, contract lint and controls in CI. Open item with its stop rule | `documentation/process/CLAUDE_CODE_SESSIONS.md` (B1); design §14 | B1 |

## 4. Tests and evidence

- **CI on revision 1 (`cbe26a9`)**:
  - `qa`: pass (skipped visibly until B1).
  - `repo-hygiene`: pass.
  - `guardrails`: G1–G4 and G6 pass; G5 fails with "sensitive paths changed; evidence block missing", which this review addresses.
- **Local checks**:
  - `pre-commit run --all-files`: pass.
  - `python3 -m unittest discover -s scripts/tests -t .`: 114 tests, OK (1 skipped).
  - Hygiene checks `adr-index`, `code-without-pyproject`, `private-files`, `secrets-scan`, `policy-render`: pass.
  - Forbidden-strings check: pass.
- **Validators**, run outside the project environment:
  - `uvx --from openapi-spec-validator==0.9.0 openapi-spec-validator api/openapi.yaml` gives `api/openapi.yaml: OK`.
  - `uvx --from check-jsonschema==0.40.0 check-jsonschema --check-metaschema api/schemas/bundle.schema.json api/schemas/model-catalogue.schema.json` gives `ok -- validation done`.
- **Positive and negative controls** (plan §7, extended in revision 2), run again on revision 2. A script that is not committed runs them with openapi-spec-validator 0.9.0, jsonschema 4.26.0 (`Draft202012Validator`) and pyyaml 6.0.5. The existing instances were updated for the revision 2 fields: a `completed` review now carries `verdict_reason`, and the export's `reason` is an enum value:

| # | Check | Expected | Result |
|---|---|---|---|
| P1 | `api/openapi.yaml` | PASS | PASS |
| P2 | Internal `$ref` to a missing component | FAIL | openapi-spec-validator 0.9.0: PASS (not detected); reference check of P15: FAIL |
| P3 | `paths` as an array | FAIL | FAIL |
| P4 | An operation's `responses` as an array | FAIL | FAIL |
| P5 | Valid `ReviewRequest` | PASS | PASS |
| P6 | Extra property; wrong type; duplicate expert | FAIL | FAIL ×3 |
| P7 | `Review` for each of the five statuses | PASS | PASS ×5 |
| P8 | `completed` without verdict; `queued` with verdict; unknown status; `cancelled` with failure | FAIL | FAIL ×4 |
| P9 | Three `Problem` codes; `Problem` with `detail` | PASS; FAIL | PASS ×3; FAIL |
| P10 | `CommitteeSession`; the same without `engine` | PASS; FAIL | PASS; FAIL |
| P11 | Both schemas against the 2020-12 meta-schema | PASS | PASS |
| P12 | Synthetic bundle and catalogue | PASS | PASS ×2 |
| P13 | Bundle: extra field; consolidator without `prompt_file`; effort outside the enum; price field in the manifest; path with `..` | FAIL | FAIL ×5 |
| P14 | Catalogue: price as a JSON number; `max_output_tokens` 0 | FAIL | FAIL ×2 |
| P15 | Contract lint: success and error responses per operation, `problem+json` errors, no `402`, typed money; every internal `$ref` resolves in the three files; an operation without an error response is caught; the O4 money table (`"0"`, `"0.000000"`, `"0.000001"`, `"0.84"`, `"-1"`, the number `0.84`) against both money types in the three files | as planned | all as expected |
| P16 (B1) | `ModelCall` with `usage` and `returned_model` null; `Cost` with `usage` null; `Review` and `Record` of V02 (established blocker, consolidator timeout); export with `model` and token counts null; export after `manipulation_attempt` without a consolidator response | PASS | PASS ×7 |
| P16 (B1) | `ModelCall` without `attempt_id`; export with a token count as a string | FAIL | FAIL ×2 |
| P17 (B2) | Catalogue with `cache_read` 5 above input 2, cache writes 3 and 4 | PASS | PASS |
| P17 (B2) | 100 000 cache-read tokens, no output: the design formula reserves 0.500000 for an actual cost of 0.500000 | PASS | PASS |
| P17 (B2) | The same with the revision 1 formula: it reserves 0.400000 | FAIL (regression) | FAIL |
| P17 (B2) | `reserved ≥ actual` over 20 000 random catalogues and usages within the bounds (seed 20261223) | PASS | PASS |
| P18 (M1) | `Review` and `ReviewSummary` `cancelled` without `cancellation_reason`; `ReviewSummary` with it | FAIL ×2; PASS | FAIL ×2; PASS |
| P19 (M4) | Purged `Record` without content | PASS | PASS |
| P19 (M4) | Purged `Record` with: the question; the artifact; a blocker title; an item detail; an assessment; a consolidation summary; a dismissal reason. Also a `Record` not marked purged whose review is; a `Record` marked purged whose review is not; a purged `Review` with a blocker rationale | FAIL | FAIL ×10 |
| P20 (M3) | `completed` without `verdict_reason`; `failed` with it; export with a free-text `reason` | FAIL | FAIL ×3 |

90 of 91 cases give the expected result. The one difference is P2, and it is a limitation of the tool: openapi-spec-validator 0.9.0 does not report an unresolved internal `$ref`. The reference check of P15 covers that property: it catches the faulty copy and finds every internal reference resolved in the three files.

The loader's semantic rules (unique ids, catalogue membership, path confinement, canaries) cannot be expressed in JSON Schema. They are tested from B1, and this PR does not claim them.

- **Carried obligation**: the versions and documentation links were verified on 2026-12-23 and are recorded in the plan §2 and design §12 (fastapi 0.168.4, langchain-anthropic 1.9.3, langchain-core 1.9.6, langgraph 1.3.6, anthropic 2.25.0).

No test calls the real model API or needs a real key. This PR contains no test.

## 5. Departures from the plan

None beyond D1–D6, which the plan declares and session `e1075af4` accepted. The P2 result differs from the plan's expectation, as §4 explains. The property is covered by P15, and no deliverable changes.

Two revision 2 corrections go beyond the plan's text but do not contradict it:
- **`verdict_reason`** is a new field of `Review`, `ReviewSummary` and the export. Plan §3.3.12a asks for an export mapped "field by field from the `Record`", and `verdict.reason` had no source in it.
- **The reservation formula now includes `cache_read`.** The plan does not fix the formula; the design document does (§6.3).

Neither changes an ADR, and the ADR amendments of revision 1 are unchanged.

## 6. The diff

All files except the dossiers, which are under `documentation/reviews/`. The plan dossier is already reviewed (`git diff dfdc4d75eee1 0b2447140f5c -- . ':!documentation/reviews'`, a diff between the base commit and the reviewed tree). The repository's `trailing-whitespace` hook removes the single space of blank context lines; apart from that, the text below is that command's output byte for byte:

````diff
diff --git a/api/openapi.yaml b/api/openapi.yaml
new file mode 100644
index 0000000..b558844
--- /dev/null
+++ b/api/openapi.yaml
@@ -0,0 +1,1326 @@
+openapi: 3.1.2
+info:
+  title: Areopagus API
+  version: 1.0.0
+  summary: Hosted, API-first review service. An expert committee advises; code computes the verdict.
+  description: |
+    The contract of Areopagus v1, written by hand (framing section 4.1). The server does not generate
+    an OpenAPI document; this file is the only contract, and contract tests check the running server
+    against it (from Story B1).
+
+    Rules that apply to every `/v1/*` operation:
+    - Authentication with `Authorization: Bearer areo_<client>_<secret>` in a global middleware, before
+      routing (A0004). A path outside this contract answers `404 not_found` after authentication.
+    - Every error is `application/problem+json` (RFC 9457) with a stable `code`. No error carries an
+      exception message, an input value, a caller-supplied property name or a provider body (A0008).
+    - Every request object refuses unknown properties (A0007).
+    - Money is a decimal string, never a JSON number (`MoneyAmount`, `PositiveMoneyAmount`).
+    - Every response carries `Cache-Control: no-store` and `X-Request-Id`.
+    - The order of checks, the review lifecycle, the idempotency and cancellation rules are in
+      `documentation/design/areopagus.md`.
+  license:
+    name: See the repository's LICENSE file
+    identifier: MIT
+servers:
+  - url: https://areopagus.example.invalid
+    description: Placeholder; the real host is deployment configuration.
+security:
+  - clientKey: []
+tags:
+  - name: reviews
+  - name: catalog
+  - name: internal
+    description: Cluster-internal; not routed from the ingress (A0003 invariant 8).
+paths:
+  /v1/reviews:
+    post:
+      tags: [reviews]
+      operationId: createReview
+      summary: Submit a review
+      description: |
+        Requires scope `reviews:create` and an `Idempotency-Key`. A refused request creates no review and
+        consumes no key. A replay of an admitted request (same client, same key, same canonical body)
+        returns `200` with the current state, whatever configuration changed since admission.
+      parameters:
+        - $ref: '#/components/parameters/IdempotencyKey'
+      requestBody:
+        required: true
+        content:
+          application/json:
+            schema:
+              $ref: '#/components/schemas/ReviewRequest'
+      responses:
+        '202':
+          description: Admitted.
+          headers:
+            Location: { $ref: '#/components/headers/Location' }
+            Cache-Control: { $ref: '#/components/headers/CacheControl' }
+            X-Request-Id: { $ref: '#/components/headers/RequestId' }
+          content:
+            application/json:
+              schema: { $ref: '#/components/schemas/ReviewAccepted' }
+        '200':
+          description: Replay of an admitted request; current state, no new admission, reservation or run.
+          headers:
+            Location: { $ref: '#/components/headers/Location' }
+            Cache-Control: { $ref: '#/components/headers/CacheControl' }
+            X-Request-Id: { $ref: '#/components/headers/RequestId' }
+          content:
+            application/json:
+              schema: { $ref: '#/components/schemas/ReviewAccepted' }
+        '400': { $ref: '#/components/responses/BadRequest' }
+        '401': { $ref: '#/components/responses/Unauthenticated' }
+        '403': { $ref: '#/components/responses/Forbidden' }
+        '409': { $ref: '#/components/responses/Conflict' }
+        '413': { $ref: '#/components/responses/PayloadTooLarge' }
+        '415': { $ref: '#/components/responses/UnsupportedMediaType' }
+        '422': { $ref: '#/components/responses/Unprocessable' }
+        '429': { $ref: '#/components/responses/TooManyRequests' }
+        '500': { $ref: '#/components/responses/InternalError' }
+        '503': { $ref: '#/components/responses/Unavailable' }
+    get:
+      tags: [reviews]
+      operationId: listReviews
+      summary: List reviews, newest first
+      description: |
+        Requires `reviews:read` (own reviews) or `reviews:read_all` (every client's reviews). Keyset
+        pagination on (`created_at` descending, `review_id`); the cursor is opaque, bound to the client
+        and the filters, valid 24 hours, and stable under concurrent inserts.
+      parameters:
+        - $ref: '#/components/parameters/StatusFilter'
+        - $ref: '#/components/parameters/Since'
+        - $ref: '#/components/parameters/ReferenceProject'
+        - $ref: '#/components/parameters/Cursor'
+        - $ref: '#/components/parameters/Limit'
+      responses:
+        '200':
+          description: One page.
+          headers:
+            Cache-Control: { $ref: '#/components/headers/CacheControl' }
+            X-Request-Id: { $ref: '#/components/headers/RequestId' }
+          content:
+            application/json:
+              schema: { $ref: '#/components/schemas/ReviewPage' }
+        '400': { $ref: '#/components/responses/BadRequest' }
+        '401': { $ref: '#/components/responses/Unauthenticated' }
+        '403': { $ref: '#/components/responses/Forbidden' }
+        '429': { $ref: '#/components/responses/TooManyRequests' }
+        '500': { $ref: '#/components/responses/InternalError' }
+  /v1/reviews/{review_id}:
+    get:
+      tags: [reviews]
+      operationId: getReview
+      summary: Status and result of a review
+      description: Requires `reviews:read` (own review) or `reviews:read_all`. Another client's review is `404`.
+      parameters:
+        - $ref: '#/components/parameters/ReviewId'
+      responses:
+        '200':
+          description: The review.
+          headers:
+            Cache-Control: { $ref: '#/components/headers/CacheControl' }
+            X-Request-Id: { $ref: '#/components/headers/RequestId' }
+          content:
+            application/json:
+              schema: { $ref: '#/components/schemas/Review' }
+        '400': { $ref: '#/components/responses/BadRequest' }
+        '401': { $ref: '#/components/responses/Unauthenticated' }
+        '403': { $ref: '#/components/responses/Forbidden' }
+        '404': { $ref: '#/components/responses/NotFound' }
+        '429': { $ref: '#/components/responses/TooManyRequests' }
+        '500': { $ref: '#/components/responses/InternalError' }
+  /v1/reviews/{review_id}:cancel:
+    post:
+      tags: [reviews]
+      operationId: cancelReview
+      summary: Cancel a review
+      description: |
+        Requires `reviews:cancel`; the client's own reviews only, even with `reviews:read_all` (A0004).
+        Idempotent. `queued` becomes `cancelled` at once (`200`). `running` records the request and stops
+        at the next node boundary (`202`, `cancel_requested: true`). A review already in a final state is
+        returned unchanged (`200`, A0014). A cancel never releases a reservation in dispatch intent and
+        never starts a model call.
+      parameters:
+        - $ref: '#/components/parameters/ReviewId'
+      responses:
+        '200':
+          description: The review, now or already in a final state.
+          headers:
+            Cache-Control: { $ref: '#/components/headers/CacheControl' }
+            X-Request-Id: { $ref: '#/components/headers/RequestId' }
+          content:
+            application/json:
+              schema: { $ref: '#/components/schemas/Review' }
+        '202':
+          description: Cancellation requested for a running review.
+          headers:
+            Cache-Control: { $ref: '#/components/headers/CacheControl' }
+            X-Request-Id: { $ref: '#/components/headers/RequestId' }
+          content:
+            application/json:
+              schema: { $ref: '#/components/schemas/Review' }
+        '400': { $ref: '#/components/responses/BadRequest' }
+        '401': { $ref: '#/components/responses/Unauthenticated' }
+        '403': { $ref: '#/components/responses/Forbidden' }
+        '404': { $ref: '#/components/responses/NotFound' }
+        '429': { $ref: '#/components/responses/TooManyRequests' }
+        '500': { $ref: '#/components/responses/InternalError' }
+        '503': { $ref: '#/components/responses/Unavailable' }
+  /v1/reviews/{review_id}/record:
+    get:
+      tags: [reviews]
+      operationId: getReviewRecord
+      summary: Full session record
+      description: |
+        Requires `reviews:read` (own review) or `reviews:read_all`. `committee-session` is the mapping of
+        a `completed` review (A0014 invariant 8); otherwise `409 not_exportable`. After content purge
+        (A0017 invariant 5), `json` keeps the retained fields and `markdown` and `committee-session`
+        answer `410 content_purged`.
+      parameters:
+        - $ref: '#/components/parameters/ReviewId'
+        - $ref: '#/components/parameters/RecordFormat'
+      responses:
+        '200':
+          description: The record in the requested format.
+          headers:
+            Cache-Control: { $ref: '#/components/headers/CacheControl' }
+            X-Request-Id: { $ref: '#/components/headers/RequestId' }
+          content:
+            application/json:
+              schema:
+                oneOf:
+                  - $ref: '#/components/schemas/Record'
+                  - $ref: '#/components/schemas/CommitteeSession'
+            text/markdown:
+              schema:
+                type: string
+        '400': { $ref: '#/components/responses/BadRequest' }
+        '401': { $ref: '#/components/responses/Unauthenticated' }
+        '403': { $ref: '#/components/responses/Forbidden' }
+        '404': { $ref: '#/components/responses/NotFound' }
+        '409': { $ref: '#/components/responses/Conflict' }
+        '410': { $ref: '#/components/responses/Gone' }
+        '429': { $ref: '#/components/responses/TooManyRequests' }
+        '500': { $ref: '#/components/responses/InternalError' }
+  /v1/estimates:
+    post:
+      tags: [reviews]
+      operationId: createEstimate
+      summary: Estimate the cost of a review
+      description: |
+        Requires `reviews:create`. Same body as a review. Computed locally from the approved model
+        catalogue's input bounds and prices: no review, no reservation, no model call and no provider
+        token counting.
+      requestBody:
+        required: true
+        content:
+          application/json:
+            schema:
+              $ref: '#/components/schemas/ReviewRequest'
+      responses:
+        '200':
+          description: The estimate.
+          headers:
+            Cache-Control: { $ref: '#/components/headers/CacheControl' }
+            X-Request-Id: { $ref: '#/components/headers/RequestId' }
+          content:
+            application/json:
+              schema: { $ref: '#/components/schemas/Estimate' }
+        '400': { $ref: '#/components/responses/BadRequest' }
+        '401': { $ref: '#/components/responses/Unauthenticated' }
+        '403': { $ref: '#/components/responses/Forbidden' }
+        '413': { $ref: '#/components/responses/PayloadTooLarge' }
+        '415': { $ref: '#/components/responses/UnsupportedMediaType' }
+        '429': { $ref: '#/components/responses/TooManyRequests' }
+        '500': { $ref: '#/components/responses/InternalError' }
+  /v1/panels:
+    get:
+      tags: [catalog]
+      operationId: listPanels
+      summary: Panels and their experts, never the prompts
+      description: Requires `catalog:read` (A0005 invariant 3).
+      responses:
+        '200':
+          description: The panels of the loaded bundle.
+          headers:
+            Cache-Control: { $ref: '#/components/headers/CacheControl' }
+            X-Request-Id: { $ref: '#/components/headers/RequestId' }
+          content:
+            application/json:
+              schema:
+                type: object
+                additionalProperties: false
+                required: [bundle_version, panels]
+                properties:
+                  bundle_version: { type: string }
+                  panels:
+                    type: array
+                    items: { $ref: '#/components/schemas/Panel' }
+        '401': { $ref: '#/components/responses/Unauthenticated' }
+        '403': { $ref: '#/components/responses/Forbidden' }
+        '429': { $ref: '#/components/responses/TooManyRequests' }
+        '500': { $ref: '#/components/responses/InternalError' }
+  /v1/panels/{panel_id}:
+    get:
+      tags: [catalog]
+      operationId: getPanel
+      summary: One panel, never its prompts
+      description: Requires `catalog:read`.
+      parameters:
+        - $ref: '#/components/parameters/PanelId'
+      responses:
+        '200':
+          description: The panel.
+          headers:
+            Cache-Control: { $ref: '#/components/headers/CacheControl' }
+            X-Request-Id: { $ref: '#/components/headers/RequestId' }
+          content:
+            application/json:
+              schema: { $ref: '#/components/schemas/Panel' }
+        '400': { $ref: '#/components/responses/BadRequest' }
+        '401': { $ref: '#/components/responses/Unauthenticated' }
+        '403': { $ref: '#/components/responses/Forbidden' }
+        '404': { $ref: '#/components/responses/NotFound' }
+        '429': { $ref: '#/components/responses/TooManyRequests' }
+        '500': { $ref: '#/components/responses/InternalError' }
+  /v1/contexts:
+    get:
+      tags: [catalog]
+      operationId: listContexts
+      summary: Contexts, never their content
+      description: Requires `catalog:read`.
+      responses:
+        '200':
+          description: The contexts of the loaded bundle.
+          headers:
+            Cache-Control: { $ref: '#/components/headers/CacheControl' }
+            X-Request-Id: { $ref: '#/components/headers/RequestId' }
+          content:
+            application/json:
+              schema:
+                type: object
+                additionalProperties: false
+                required: [bundle_version, contexts]
+                properties:
+                  bundle_version: { type: string }
+                  contexts:
+                    type: array
+                    items: { $ref: '#/components/schemas/ContextSummary' }
+        '401': { $ref: '#/components/responses/Unauthenticated' }
+        '403': { $ref: '#/components/responses/Forbidden' }
+        '429': { $ref: '#/components/responses/TooManyRequests' }
+        '500': { $ref: '#/components/responses/InternalError' }
+  /healthz:
+    get:
+      tags: [internal]
+      operationId: healthz
+      summary: Liveness
+      x-internal: true
+      security: []
+      responses:
+        '200':
+          description: The process is alive.
+          content:
+            application/json:
+              schema:
+                type: object
+                additionalProperties: false
+                required: [status]
+                properties:
+                  status: { const: ok }
+        '500': { $ref: '#/components/responses/InternalError' }
+  /readyz:
+    get:
+      tags: [internal]
+      operationId: readyz
+      summary: Readiness and states
+      x-internal: true
+      security: []
+      responses:
+        '200':
+          description: Ready to admit reviews.
+          content:
+            application/json:
+              schema: { $ref: '#/components/schemas/Readiness' }
+        '503':
+          description: Not ready; the states say why.
+          headers:
+            Retry-After: { $ref: '#/components/headers/RetryAfter' }
+          content:
+            application/json:
+              schema: { $ref: '#/components/schemas/Readiness' }
+        '500': { $ref: '#/components/responses/InternalError' }
+components:
+  securitySchemes:
+    clientKey:
+      type: http
+      scheme: bearer
+      description: |
+        A client key `areo_<client id>_<secret>`: client id `[a-z0-9]{3,32}`, secret 43 to 128 URL-safe
+        characters (A0004 invariant 2). Scopes, checked by the middleware: `reviews:create`,
+        `reviews:read`, `reviews:read_all`, `reviews:cancel`, `catalog:read`.
+  parameters:
+    IdempotencyKey:
+      name: Idempotency-Key
+      in: header
+      required: true
+      description: 1 to 128 visible ASCII characters, unique per client; expires 24 hours after the review reaches a final status (A0017 invariant 4).
+      schema:
+        type: string
+        pattern: '^[\x21-\x7E]{1,128}$'
+    ReviewId:
+      name: review_id
+      in: path
+      required: true
+      schema: { type: string, format: uuid }
+    PanelId:
+      name: panel_id
+      in: path
+      required: true
+      schema: { $ref: '#/components/schemas/Id' }
+    RecordFormat:
+      name: format
+      in: query
+      required: true
+      schema:
+        type: string
+        enum: [markdown, json, committee-session]
+    StatusFilter:
+      name: status
+      in: query
+      required: false
+      schema: { $ref: '#/components/schemas/ReviewStatus' }
+    Since:
+      name: since
+      in: query
+      required: false
+      description: Reviews created at or after this instant (RFC 3339).
+      schema: { type: string, format: date-time }
+    ReferenceProject:
+      name: reference_project
+      in: query
+      required: false
+      schema: { $ref: '#/components/schemas/ReferenceLabel' }
+    Cursor:
+      name: cursor
+      in: query
+      required: false
+      description: Opaque; from `next_cursor` of the previous page, with the same filters.
+      schema: { type: string, minLength: 1, maxLength: 512 }
+    Limit:
+      name: limit
+      in: query
+      required: false
+      schema: { type: integer, minimum: 1, maximum: 100, default: 20 }
+  headers:
+    Location:
+      description: '`/v1/reviews/{review_id}`'
+      schema: { type: string }
+    CacheControl:
+      description: Always `no-store`.
+      schema: { type: string, const: no-store }
+    RequestId:
+      description: Equal to the problem's `request_id` on errors.
+      schema: { type: string }
+    RetryAfter:
+      description: Seconds before a retry may succeed, when known (RFC 9110).
+      schema: { type: integer, minimum: 1 }
+    WWWAuthenticate:
+      description: '`Bearer realm="areopagus"`, without error description.'
+      schema: { type: string }
+    Allow:
+      description: Methods allowed on the path (RFC 9110).
+      schema: { type: string }
+  responses:
+    BadRequest:
+      description: '`invalid_request`, `invalid_expert_selection`, `idempotency_key_missing`, `idempotency_key_invalid`, `invalid_cursor`.'
+      headers:
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+    Unauthenticated:
+      description: '`unauthenticated`: missing, malformed or unknown key, or disabled client.'
+      headers:
+        WWW-Authenticate: { $ref: '#/components/headers/WWWAuthenticate' }
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+    Forbidden:
+      description: '`forbidden`: valid key, scope missing.'
+      headers:
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+    NotFound:
+      description: '`not_found`: unknown path, review absent or of another client, unknown panel.'
+      headers:
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+    MethodNotAllowed:
+      description: '`method_not_allowed`: known path, method outside the contract. Returned on every path of this contract.'
+      headers:
+        Allow: { $ref: '#/components/headers/Allow' }
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+    Conflict:
+      description: '`idempotency_conflict` (same key, different body) or `not_exportable` (`committee-session` of a review not `completed`).'
+      headers:
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+    Gone:
+      description: '`content_purged`: the format needs content removed by retention.'
+      headers:
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+    PayloadTooLarge:
+      description: '`payload_too_large`: body, content, question or title above its limit.'
+      headers:
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+    UnsupportedMediaType:
+      description: '`unsupported_media_type`: body not `application/json`.'
+      headers:
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+    Unprocessable:
+      description: '`artifact_rejected` (with `category`), `request_budget_exceeded`, `panel_budget_exceeded`.'
+      headers:
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+    TooManyRequests:
+      description: '`rate_limited`, `client_budget_exceeded` (until the next UTC midnight).'
+      headers:
+        Retry-After: { $ref: '#/components/headers/RetryAfter' }
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+    InternalError:
+      description: '`internal_error`; the exception type is in the event only.'
+      headers:
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+    Unavailable:
+      description: '`queue_full`, `observability_unavailable`, `store_unavailable`, `spend_reconciliation_required`, `service_budget_exceeded`.'
+      headers:
+        Retry-After: { $ref: '#/components/headers/RetryAfter' }
+        Cache-Control: { $ref: '#/components/headers/CacheControl' }
+        X-Request-Id: { $ref: '#/components/headers/RequestId' }
+      content:
+        application/problem+json:
+          schema: { $ref: '#/components/schemas/Problem' }
+  schemas:
+    Id:
+      type: string
+      pattern: '^[a-z0-9][a-z0-9-]{0,31}$'
+    ReviewType:
+      description: Defined by the panel (framing H1); v1 panels use `plan_review`, `pr_review`, `experiment_review`, `general`.
+      type: string
+      pattern: '^[a-z][a-z0-9_]{0,31}$'
+    ReferenceLabel:
+      description: Opaque label, stored and returned, never used to fetch anything (A0011 invariant 8).
+      type: string
+      minLength: 1
+      maxLength: 64
+      pattern: '^[A-Za-z0-9._#/-]+$'
+    SessionId:
+      type: string
+      pattern: '^[0-9a-f]{8}$'
+    MoneyAmount:
+      description: Decimal string in USD, zero or positive, at most six decimals.
+      type: string
+      pattern: '^(0|[1-9][0-9]{0,5})(\.[0-9]{1,6})?$'
+    PositiveMoneyAmount:
+      description: Decimal string in USD, strictly positive, at most six decimals; every representation of zero is refused.
+      type: string
+      pattern: '^(0|[1-9][0-9]{0,5})(\.[0-9]{1,6})?$'
+      not:
+        pattern: '^0(\.0{1,6})?$'
+    Effort:
+      type: string
+      enum: [low, medium, high, xhigh, max]
+    ReviewStatus:
+      type: string
+      enum: [queued, running, completed, failed, cancelled]
+    Verdict:
+      type: string
+      enum: [PASSED, REJECTED, INCONCLUSIVE]
+    VerdictReason:
+      description: The first condition of the verdict rule that decided the verdict, in the rule's order (A0014; design section 5).
+      type: string
+      enum:
+        - manipulation_attempt
+        - blocker_item
+        - established_blocker_not_dismissed
+        - mapping_defect_on_blocker
+        - consolidator_failed_with_blocker
+        - quorum_not_reached
+        - mandatory_expert_failed
+        - insufficient_evidence
+        - blocker_dismissed
+        - mapping_defect
+        - no_defect
+    Severity:
+      type: string
+      enum: [blocker, major, minor, info]
+    ReviewFailureCode:
+      type: string
+      enum:
+        - interrupted
+        - timeout
+        - budget_exceeded
+        - observability_unavailable
+        - store_unavailable
+        - spend_reconciliation_required
+        - no_expert_succeeded
+        - consolidator_failed
+    ExpertFailureCode:
+      type: string
+      enum:
+        - output_rejected
+        - output_invalid
+        - output_truncated
+        - provider_refusal
+        - provider_error
+        - timeout
+        - request_rejected
+        - model_mismatch
+        - model_not_allowed
+        - gate_refused
+    AttemptOutcome:
+      type: string
+      enum: [settled, released, unknown, request_rejected, model_mismatch]
+    CancellationReason:
+      type: string
+      enum: [client_request]
+    ReconciliationStatus:
+      description: For a review, aggregated by priority (pending over reconciled over not_needed), never summed.
+      type: string
+      enum: [not_needed, pending, reconciled]
+    Problem:
+      description: RFC 9457 problem details. No `detail` member, so that no free text can carry content.
+      type: object
+      additionalProperties: false
+      required: [type, title, status, code, request_id]
+      properties:
+        type:
+          description: '`https://example.invalid/problems/<code>`: a stable identifier, not a link to fetch.'
+          type: string
+          format: uri
+        title: { type: string, maxLength: 120 }
+        status: { type: integer, minimum: 400, maximum: 599 }
+        code:
+          type: string
+          enum:
+            - invalid_request
+            - invalid_expert_selection
+            - idempotency_key_missing
+            - idempotency_key_invalid
+            - invalid_cursor
+            - unauthenticated
+            - forbidden
+            - not_found
+            - method_not_allowed
+            - idempotency_conflict
+            - not_exportable
+            - content_purged
+            - payload_too_large
+            - unsupported_media_type
+            - artifact_rejected
+            - request_budget_exceeded
+            - panel_budget_exceeded
+            - rate_limited
+            - client_budget_exceeded
+            - internal_error
+            - service_budget_exceeded
+            - queue_full
+            - observability_unavailable
+            - store_unavailable
+            - spend_reconciliation_required
+        request_id: { type: string, maxLength: 64 }
+        reason:
+          description: Fixed per code; for `invalid_request` one of unknown_field, wrong_type, missing_field, invalid_value; for `invalid_expert_selection` one of duplicate, unknown_expert, mandatory_missing, below_quorum.
+          type: string
+          enum:
+            - unknown_field
+            - wrong_type
+            - missing_field
+            - invalid_value
+            - duplicate
+            - unknown_expert
+            - mandatory_missing
+            - below_quorum
+        category:
+          description: Scan refusals only (A0015 invariant 2).
+          type: string
+          enum: [secret_pattern, high_entropy, forbidden_string, delimiter_collision]
+        retry_after_s: { type: integer, minimum: 1 }
+        field:
+          description: JSON Pointer to a property declared by this contract, built from the schema, never from the input. Absent for an unknown property.
+          type: string
+          maxLength: 128
+          pattern: '^(/[a-z_]+|/[0-9]+)+$'
+    Artifact:
+      type: object
+      additionalProperties: false
+      required: [format, title, content]
+      properties:
+        format:
+          type: string
+          enum: [markdown, json, text, diff]
+        title: { type: string, minLength: 1, maxLength: 200 }
+        content:
+          description: At most 256 KiB in UTF-8 (checked in bytes by the server). A `json` artifact must parse.
+          type: string
+          minLength: 1
+          maxLength: 262144
+    Reference:
+      type: object
+      additionalProperties: false
+      properties:
+        project: { $ref: '#/components/schemas/ReferenceLabel' }
+        story: { $ref: '#/components/schemas/ReferenceLabel' }
+        issue: { $ref: '#/components/schemas/ReferenceLabel' }
+    ReviewRequest:
+      type: object
+      additionalProperties: false
+      required: [type, panel, context, artifact, question]
+      properties:
+        type: { $ref: '#/components/schemas/ReviewType' }
+        panel: { $ref: '#/components/schemas/Id' }
+        context: { $ref: '#/components/schemas/Id' }
+        artifact: { $ref: '#/components/schemas/Artifact' }
+        question:
+          description: At most 8 KiB in UTF-8.
+          type: string
+          minLength: 1
+          maxLength: 8192
+        reference: { $ref: '#/components/schemas/Reference' }
+        experts:
+          description: |
+            Narrows the experts that run; never the panel's quorum, mandatory experts or verdict rule.
+            Valid only with no duplicate, panel experts only, every mandatory expert, and at least the
+            panel's quorum; with quorum "all", only the whole panel. Otherwise `400 invalid_expert_selection`.
+          type: array
+          minItems: 1
+          maxItems: 16
+          uniqueItems: true
+          items: { $ref: '#/components/schemas/Id' }
+        budget_usd:
+          description: Lowers, never raises, a cap (A0014 invariant 4).
+          $ref: '#/components/schemas/PositiveMoneyAmount'
+    Estimate:
+      type: object
+      additionalProperties: false
+      required: [low_usd, high_usd, catalogue_version, price_version, panel, context, experts]
+      properties:
+        low_usd: { $ref: '#/components/schemas/MoneyAmount' }
+        high_usd:
+          description: The worst case the gates would reserve for the whole review.
+          $ref: '#/components/schemas/MoneyAmount'
+        catalogue_version: { type: string }
+        price_version: { type: string }
+        panel: { type: string, description: '`<id>@<version>`' }
+        context: { type: string, description: '`<id>@<version>`' }
+        experts:
+          type: array
+          items: { $ref: '#/components/schemas/Id' }
+    Links:
+      type: object
+      additionalProperties: false
+      required: [self]
+      properties:
+        self: { type: string, description: '`/v1/reviews/{review_id}`' }
+    ReviewAccepted:
+      type: object
+      additionalProperties: false
+      required: [review_id, session_id, status, created_at, links, estimate]
+      properties:
+        review_id: { type: string, format: uuid }
+        session_id: { $ref: '#/components/schemas/SessionId' }
+        status:
+          description: The current status; on a replay it may be final.
+          $ref: '#/components/schemas/ReviewStatus'
+        created_at: { type: string, format: date-time }
+        links: { $ref: '#/components/schemas/Links' }
+        estimate: { $ref: '#/components/schemas/Estimate' }
+    MoneyFields:
+      description: Reserved, actual and charged amounts, shared by `Money`, `Cost` and `ModelCall`. `actual_usd` is null whenever one attempt has unresolved usage; `charged_usd` always includes the full amount held against the caps.
+      type: object
+      required: [reserved_usd, actual_usd, charged_usd, reconciliation_status]
+      properties:
+        reserved_usd: { $ref: '#/components/schemas/MoneyAmount' }
+        actual_usd:
+          oneOf:
+            - $ref: '#/components/schemas/MoneyAmount'
+            - type: 'null'
+        charged_usd: { $ref: '#/components/schemas/MoneyAmount' }
+        reconciliation_status: { $ref: '#/components/schemas/ReconciliationStatus' }
+    Money:
+      allOf:
+        - $ref: '#/components/schemas/MoneyFields'
+      type: object
+      unevaluatedProperties: false
+    Usage:
+      type: object
+      additionalProperties: false
+      required: [input_tokens, output_tokens, cache_read_tokens, cache_write_tokens]
+      properties:
+        input_tokens: { type: integer, minimum: 0 }
+        output_tokens: { type: integer, minimum: 0 }
+        cache_read_tokens: { type: integer, minimum: 0 }
+        cache_write_tokens: { type: integer, minimum: 0 }
+    Cost:
+      allOf:
+        - $ref: '#/components/schemas/MoneyFields'
+      type: object
+      unevaluatedProperties: false
+      required: [usage]
+      properties:
+        usage:
+          description: Sum of the attempts' usage; null when one attempt has unknown usage, as `actual_usd` (design section 6.4). Never estimated.
+          oneOf:
+            - $ref: '#/components/schemas/Usage'
+            - type: 'null'
+    ModelCall:
+      description: One model call attempt (A0014 invariant 7).
+      type: object
+      unevaluatedProperties: false
+      allOf:
+        - $ref: '#/components/schemas/MoneyFields'
+      required: [attempt_id, node, attempt, requested_model, returned_model, effort, fallback_used, outcome, catalogue_version, price_version, usage]
+      properties:
+        attempt_id:
+          description: Opaque id of the spend-ledger row of this attempt, also carried by the reservation events; no content.
+          type: string
+          format: uuid
+        node:
+          description: The expert id, or `consolidator`.
+          type: string
+          pattern: '^[a-z0-9][a-z0-9-]{0,31}$'
+        attempt: { type: integer, minimum: 1 }
+        requested_model: { type: string }
+        returned_model:
+          description: The model id returned by the provider; null when no response was received.
+          oneOf:
+            - type: string
+            - type: 'null'
+        effort: { $ref: '#/components/schemas/Effort' }
+        fallback_used: { type: boolean }
+        outcome: { $ref: '#/components/schemas/AttemptOutcome' }
+        catalogue_version: { type: string }
+        price_version: { type: string }
+        usage:
+          description: The provider's usage; null when it is unknown (no response, or a response without usage).
+          oneOf:
+            - $ref: '#/components/schemas/Usage'
+            - type: 'null'
+    Versions:
+      type: object
+      additionalProperties: false
+      required: [verdict_rule, panel, context, bundle, catalogue, price, build_sha]
+      properties:
+        verdict_rule: { type: string }
+        panel: { type: string, description: '`<id>@<version>`' }
+        context: { type: string, description: '`<id>@<version>`' }
+        bundle: { type: string }
+        catalogue: { type: string, description: Catalogue version at admission; each call records its own. }
+        price: { type: string }
+        build_sha: { type: string, pattern: '^[0-9a-f]{40}$' }
+    Timing:
+      type: object
+      additionalProperties: false
+      required: [created_at]
+      properties:
+        created_at: { type: string, format: date-time }
+        started_at: { type: string, format: date-time }
+        finished_at: { type: string, format: date-time }
+        queued_ms: { type: integer, minimum: 0 }
+        run_ms: { type: integer, minimum: 0 }
+    Failure:
+      type: object
+      additionalProperties: false
+      required: [code]
+      properties:
+        code: { $ref: '#/components/schemas/ReviewFailureCode' }
+    FailedExpert:
+      type: object
+      additionalProperties: false
+      required: [expert, code]
+      properties:
+        expert: { $ref: '#/components/schemas/Id' }
+        code: { $ref: '#/components/schemas/ExpertFailureCode' }
+    Blocker:
+      description: '`title` and `rationale` are absent after content purge.'
+      type: object
+      additionalProperties: false
+      required: [id, severity, original_severity, raised_by, finding_ids]
+      properties:
+        id: { type: string, pattern: '^B[0-9]{1,3}$' }
+        severity: { $ref: '#/components/schemas/Severity' }
+        original_severity: { $ref: '#/components/schemas/Severity' }
+        raised_by:
+          type: array
+          items: { $ref: '#/components/schemas/Id' }
+        finding_ids:
+          description: Expert finding ids `<expert>-<n>`, assigned by code (A0014).
+          type: array
+          items: { type: string, pattern: '^[a-z0-9][a-z0-9-]{0,31}-[0-9]{1,4}$' }
+        category: { type: string, maxLength: 64 }
+        title: { type: string, maxLength: 300 }
+        rationale: { type: string, maxLength: 4000 }
+    Review:
+      description: |
+        Full state of a review. The constraints between `status`, `verdict`, `failure` and
+        `cancel_requested` are in `oneOf`. After content purge, `content_purged_at` is set and blocker
+        titles and rationales are absent; verdict, counts, costs and versions remain.
+      type: object
+      additionalProperties: false
+      required: [review_id, session_id, status, type, panel, context, client_id, experts_used, cost, models, versions, timing]
+      properties:
+        review_id: { type: string, format: uuid }
+        session_id: { $ref: '#/components/schemas/SessionId' }
+        status: { $ref: '#/components/schemas/ReviewStatus' }
+        verdict: { $ref: '#/components/schemas/Verdict' }
+        verdict_reason: { $ref: '#/components/schemas/VerdictReason' }
+        failure: { $ref: '#/components/schemas/Failure' }
+        cancel_requested: { type: boolean }
+        cancellation_reason: { $ref: '#/components/schemas/CancellationReason' }
+        type: { $ref: '#/components/schemas/ReviewType' }
+        panel: { $ref: '#/components/schemas/Id' }
+        context: { $ref: '#/components/schemas/Id' }
+        client_id: { type: string, pattern: '^[a-z0-9]{3,32}$' }
+        reference: { $ref: '#/components/schemas/Reference' }
+        experts_used:
+          type: array
+          items: { $ref: '#/components/schemas/Id' }
+        failed_experts:
+          type: array
+          items: { $ref: '#/components/schemas/FailedExpert' }
+        blocker_count: { type: integer, minimum: 0 }
+        blockers:
+          type: array
+          items: { $ref: '#/components/schemas/Blocker' }
+        insufficient_evidence: { type: boolean }
+        cost: { $ref: '#/components/schemas/Cost' }
+        models:
+          type: array
+          items: { $ref: '#/components/schemas/ModelCall' }
+        versions: { $ref: '#/components/schemas/Versions' }
+        timing: { $ref: '#/components/schemas/Timing' }
+        content_purged_at: { type: string, format: date-time }
+      dependentSchemas:
+        content_purged_at:
+          properties:
+            blockers:
+              items: { $ref: '#/components/schemas/PurgedText' }
+      oneOf:
+        - $ref: '#/components/schemas/QueuedConstraint'
+        - $ref: '#/components/schemas/RunningConstraint'
+        - $ref: '#/components/schemas/CompletedConstraint'
+        - $ref: '#/components/schemas/FailedConstraint'
+        - $ref: '#/components/schemas/CancelledConstraint'
+    ReviewSummary:
+      type: object
+      additionalProperties: false
+      required: [review_id, session_id, status, type, panel, reference, cost, timing]
+      properties:
+        review_id: { type: string, format: uuid }
+        session_id: { $ref: '#/components/schemas/SessionId' }
+        status: { $ref: '#/components/schemas/ReviewStatus' }
+        verdict: { $ref: '#/components/schemas/Verdict' }
+        verdict_reason: { $ref: '#/components/schemas/VerdictReason' }
+        failure: { $ref: '#/components/schemas/Failure' }
+        cancel_requested: { type: boolean }
+        cancellation_reason: { $ref: '#/components/schemas/CancellationReason' }
+        type: { $ref: '#/components/schemas/ReviewType' }
+        panel: { $ref: '#/components/schemas/Id' }
+        reference: { $ref: '#/components/schemas/Reference' }
+        cost: { $ref: '#/components/schemas/Money' }
+        timing: { $ref: '#/components/schemas/Timing' }
+      oneOf:
+        - $ref: '#/components/schemas/QueuedConstraint'
+        - $ref: '#/components/schemas/RunningConstraint'
+        - $ref: '#/components/schemas/CompletedConstraint'
+        - $ref: '#/components/schemas/FailedConstraint'
+        - $ref: '#/components/schemas/CancelledConstraint'
+    QueuedConstraint:
+      properties:
+        status: { const: queued }
+        cancel_requested: { const: false }
+      required: [status, cancel_requested]
+      not:
+        anyOf:
+          - required: [verdict]
+          - required: [verdict_reason]
+          - required: [failure]
+          - required: [cancellation_reason]
+    RunningConstraint:
+      properties:
+        status: { const: running }
+      required: [status, cancel_requested]
+      not:
+        anyOf:
+          - required: [verdict]
+          - required: [verdict_reason]
+          - required: [failure]
+          - required: [cancellation_reason]
+    CompletedConstraint:
+      properties:
+        status: { const: completed }
+      required: [status, verdict, verdict_reason]
+      not:
+        anyOf:
+          - required: [failure]
+          - required: [cancel_requested]
+          - required: [cancellation_reason]
+    FailedConstraint:
+      properties:
+        status: { const: failed }
+      required: [status, failure]
+      not:
+        anyOf:
+          - required: [verdict]
+          - required: [verdict_reason]
+          - required: [cancel_requested]
+          - required: [cancellation_reason]
+    CancelledConstraint:
+      properties:
+        status: { const: cancelled }
+      required: [status, cancellation_reason]
+      not:
+        anyOf:
+          - required: [verdict]
+          - required: [verdict_reason]
+          - required: [failure]
+          - required: [cancel_requested]
+    ReviewPage:
+      type: object
+      additionalProperties: false
+      required: [items]
+      properties:
+        items:
+          type: array
+          items: { $ref: '#/components/schemas/ReviewSummary' }
+        next_cursor: { type: string, description: Absent on the last page. }
+    ExpertItem:
+      description: One expert finding; `title` and `detail` are absent after content purge.
+      type: object
+      additionalProperties: false
+      required: [id, severity, category]
+      properties:
+        id: { type: string, pattern: '^[a-z0-9][a-z0-9-]{0,31}-[0-9]{1,4}$' }
+        severity: { $ref: '#/components/schemas/Severity' }
+        category:
+          description: '`manipulation_attempt` gives `REJECTED` in code (A0015).'
+          type: string
+          maxLength: 64
+        title: { type: string, maxLength: 300 }
+        detail: { type: string, maxLength: 8000 }
+    ExpertFindings:
+      type: object
+      additionalProperties: false
+      required: [expert, outcome, items]
+      properties:
+        expert: { $ref: '#/components/schemas/Id' }
+        outcome:
+          type: string
+          enum: [succeeded, failed]
+        failure_code: { $ref: '#/components/schemas/ExpertFailureCode' }
+        assessment: { type: string, maxLength: 8000 }
+        items:
+          type: array
+          items: { $ref: '#/components/schemas/ExpertItem' }
+    Dismissal:
+      type: object
+      additionalProperties: false
+      required: [finding_id]
+      properties:
+        finding_id: { type: string, pattern: '^[a-z0-9][a-z0-9-]{0,31}-[0-9]{1,4}$' }
+        reason: { type: string, maxLength: 2000 }
+    Consolidation:
+      description: Text fields are absent after content purge.
+      type: object
+      additionalProperties: false
+      required: [outcome, insufficient_evidence, dismissed, mapping_defects]
+      properties:
+        outcome:
+          type: string
+          enum: [succeeded, failed, not_run]
+        insufficient_evidence: { type: boolean }
+        summary: { type: string, maxLength: 8000 }
+        disagreements:
+          type: array
+          items: { type: string, maxLength: 2000 }
+        dismissed:
+          type: array
+          items: { $ref: '#/components/schemas/Dismissal' }
+        mapping_defects:
+          type: array
+          items:
+            type: string
+            enum: [unknown_id, covered_and_dismissed, dismissal_without_reason, blocker_unmapped]
+    Record:
+      description: The detailed record (`format=json`). After content purge, `artifact`, `question` and all text fields are absent and `content_purged_at` is set.
+      type: object
+      additionalProperties: false
+      required: [record_version, review, findings, consolidation]
+      properties:
+        record_version: { const: 1 }
+        review: { $ref: '#/components/schemas/Review' }
+        artifact: { $ref: '#/components/schemas/Artifact' }
+        question: { type: string, maxLength: 8192 }
+        findings:
+          type: array
+          items: { $ref: '#/components/schemas/ExpertFindings' }
+        consolidation: { $ref: '#/components/schemas/Consolidation' }
+        content_purged_at: { type: string, format: date-time }
+      dependentSchemas:
+        content_purged_at:
+          description: After content purge no content field remains, at any depth (A0017 invariant 5).
+          not:
+            anyOf:
+              - required: [artifact]
+              - required: [question]
+          properties:
+            review:
+              required: [content_purged_at]
+            findings:
+              items:
+                not: { required: [assessment] }
+                properties:
+                  items:
+                    items: { $ref: '#/components/schemas/PurgedText' }
+            consolidation:
+              not:
+                anyOf:
+                  - required: [summary]
+                  - required: [disagreements]
+              properties:
+                dismissed:
+                  items: { $ref: '#/components/schemas/PurgedText' }
+      if:
+        required: [review]
+        properties:
+          review: { required: [content_purged_at] }
+      then:
+        required: [content_purged_at]
+    PurgedText:
+      description: Constraint applied after content purge to a blocker, an expert item or a dismissal; its text fields are absent.
+      not:
+        anyOf:
+          - required: [title]
+          - required: [rationale]
+          - required: [detail]
+          - required: [reason]
+    TokenCount:
+      oneOf:
+        - type: integer
+          minimum: 0
+        - type: 'null'
+    StringList:
+      type: array
+      items: { type: string, maxLength: 4000 }
+    CommitteeSession:
+      description: |
+        Mapping of a `completed` review into the current committee's session shape (framing section 4.5,
+        A0014 invariant 8), computed only from the persisted `Record`, so that it is reproducible from the
+        store until content purge. Every field has a source, a deterministic transformation and a value
+        when the source is unavailable (`null` or `[]`): design document section 13. Every `completed`
+        review that the decision table allows can be exported, including one whose consolidator failed.
+        Fields produced only by today's engine are added with explicit empty values once their exact
+        names are confirmed (Story B5); nothing is invented.
+      type: object
+      additionalProperties: false
+      required:
+        - session_id
+        - timestamp
+        - question
+        - session_type
+        - issue_ref
+        - experts_used
+        - expert_versions
+        - model
+        - finops
+        - advisory_only
+        - human_review_required
+        - engine
+        - export_version
+        - expert_opinions
+        - verdict
+      properties:
+        session_id: { $ref: '#/components/schemas/SessionId' }
+        timestamp: { type: string, format: date-time }
+        question: { type: string, maxLength: 8192 }
+        session_type: { $ref: '#/components/schemas/ReviewType' }
+        issue_ref:
+          oneOf:
+            - $ref: '#/components/schemas/ReferenceLabel'
+            - type: 'null'
+        experts_used:
+          type: array
+          items: { $ref: '#/components/schemas/Id' }
+        expert_versions:
+          type: object
+          additionalProperties: { type: string }
+        model:
+          description: The model returned by the provider for the consolidator's last attempt; null when no provider response was received (for example a consolidator timeout after an established blocker, decision row V02). Never the requested model in its place.
+          oneOf:
+            - type: string
+            - type: 'null'
+        finops:
+          type: object
+          additionalProperties: false
+          description: From `review.cost`. Token counts are null when `review.cost.usage` is null (one attempt with unknown usage); they are never estimated.
+          required: [actual_usd, charged_usd, input_tokens, output_tokens, cache_read_tokens]
+          properties:
+            actual_usd:
+              oneOf:
+                - $ref: '#/components/schemas/MoneyAmount'
+                - type: 'null'
+            charged_usd: { $ref: '#/components/schemas/MoneyAmount' }
+            input_tokens: { $ref: '#/components/schemas/TokenCount' }
+            output_tokens: { $ref: '#/components/schemas/TokenCount' }
+            cache_read_tokens: { $ref: '#/components/schemas/TokenCount' }
+        advisory_only: { const: true }
+        human_review_required: { const: true }
+        engine: { const: areopagus }
+        export_version: { const: 1 }
+        expert_opinions:
+          type: array
+          items:
+            type: object
+            additionalProperties: false
+            required: [expert_id, score, confidence, key_findings, evidence_refs, risks, recommendations]
+            properties:
+              expert_id: { $ref: '#/components/schemas/Id' }
+              score:
+                oneOf:
+                  - type: number
+                    minimum: 0
+                    maximum: 10
+                  - type: 'null'
+              confidence:
+                oneOf:
+                  - type: number
+                    minimum: 0
+                    maximum: 1
+                  - type: 'null'
+              key_findings: { $ref: '#/components/schemas/StringList' }
+              evidence_refs: { $ref: '#/components/schemas/StringList' }
+              risks: { $ref: '#/components/schemas/StringList' }
+              recommendations: { $ref: '#/components/schemas/StringList' }
+        verdict:
+          type: object
+          additionalProperties: false
+          required: [status, code, reason, consensus_strength, areas_of_agreement, areas_of_dissent, for, against, blockers, recommendations]
+          properties:
+            status: { $ref: '#/components/schemas/Verdict' }
+            code:
+              description: The verdict rule id, `review.versions.verdict_rule`.
+              type: string
+              maxLength: 64
+            reason: { $ref: '#/components/schemas/VerdictReason' }
+            consensus_strength:
+              oneOf:
+                - type: number
+                  minimum: 0
+                  maximum: 1
+                - type: 'null'
+            areas_of_agreement: { $ref: '#/components/schemas/StringList' }
+            areas_of_dissent: { $ref: '#/components/schemas/StringList' }
+            for: { $ref: '#/components/schemas/StringList' }
+            against: { $ref: '#/components/schemas/StringList' }
+            blockers: { $ref: '#/components/schemas/StringList' }
+            recommendations: { $ref: '#/components/schemas/StringList' }
+    PanelExpert:
+      type: object
+      additionalProperties: false
+      required: [id, role, model, effort, mandatory]
+      properties:
+        id: { $ref: '#/components/schemas/Id' }
+        role: { type: string, maxLength: 200 }
+        model: { type: string }
+        effort: { $ref: '#/components/schemas/Effort' }
+        mandatory: { type: boolean }
+        fallback_model: { type: string }
+    Panel:
+      description: Never prompt text or canaries (A0005 invariant 3).
+      type: object
+      additionalProperties: false
+      required: [id, version, review_types, quorum, experts, consolidator]
+      properties:
+        id: { $ref: '#/components/schemas/Id' }
+        version: { type: integer, minimum: 1 }
+        review_types:
+          type: array
+          items: { $ref: '#/components/schemas/ReviewType' }
+        quorum:
+          oneOf:
+            - const: all
+            - type: integer
+              minimum: 1
+        experts:
+          type: array
+          items: { $ref: '#/components/schemas/PanelExpert' }
+        consolidator:
+          type: object
+          additionalProperties: false
+          required: [model, effort]
+          properties:
+            model: { type: string }
+            effort: { $ref: '#/components/schemas/Effort' }
+    ContextSummary:
+      description: Never the content.
+      type: object
+      additionalProperties: false
+      required: [id, version, size_bytes]
+      properties:
+        id: { $ref: '#/components/schemas/Id' }
+        version: { type: integer, minimum: 1 }
+        size_bytes: { type: integer, minimum: 0 }
+    Readiness:
+      type: object
+      additionalProperties: false
+      required: [observability, store, spend]
+      properties:
+        observability:
+          type: string
+          enum: [HEALTHY, DEGRADED, UNAVAILABLE]
+        store:
+          type: string
+          enum: [ok, unavailable]
+        spend:
+          type: string
+          enum: [OK, RECONCILIATION_REQUIRED]
diff --git a/api/schemas/bundle.schema.json b/api/schemas/bundle.schema.json
new file mode 100644
index 0000000..a2fdc83
--- /dev/null
+++ b/api/schemas/bundle.schema.json
@@ -0,0 +1,161 @@
+{
+  "$schema": "https://json-schema.org/draft/2020-12/schema",
+  "$id": "https://example.invalid/areopagus/schemas/bundle.schema.json",
+  "title": "Areopagus bundle manifest",
+  "description": "The manifest (bundle.yaml, read as JSON data) of the private bundle of panels, prompts and contexts (A0005). It holds composition only: no price, no input bound, no model limit (those live in the approved model catalogue) and no canary (each prompt file carries its own). Rules that JSON Schema cannot express (unique ids, models present and enabled in the catalogue, max_tokens within the catalogue limit, supported effort, permitted fallback, quorum within the number of experts, panel cap within the server maximum, confined file paths, one canary per prompt file) are checked by the loader; see documentation/design/areopagus.md.",
+  "type": "object",
+  "additionalProperties": false,
+  "required": ["schema_version", "bundle_version", "panels", "contexts"],
+  "properties": {
+    "schema_version": {
+      "description": "Version of this schema.",
+      "const": 1
+    },
+    "bundle_version": {
+      "description": "Version of the bundle, recorded in every review result (A0005 invariant 4).",
+      "type": "string",
+      "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"
+    },
+    "panels": {
+      "type": "array",
+      "minItems": 1,
+      "maxItems": 32,
+      "items": { "$ref": "#/$defs/Panel" }
+    },
+    "contexts": {
+      "type": "array",
+      "minItems": 1,
+      "maxItems": 64,
+      "items": { "$ref": "#/$defs/Context" }
+    }
+  },
+  "$defs": {
+    "Id": {
+      "type": "string",
+      "pattern": "^[a-z0-9][a-z0-9-]{0,31}$"
+    },
+    "ModelId": {
+      "type": "string",
+      "pattern": "^[a-z0-9][a-z0-9.-]{0,127}$"
+    },
+    "Effort": {
+      "type": "string",
+      "enum": ["low", "medium", "high", "xhigh", "max"]
+    },
+    "PositiveMoneyAmount": {
+      "description": "Decimal string, strictly positive, at most six decimals. Every representation of zero is refused.",
+      "type": "string",
+      "pattern": "^(0|[1-9][0-9]{0,5})(\\.[0-9]{1,6})?$",
+      "not": { "pattern": "^0(\\.0{1,6})?$" }
+    },
+    "RelativePath": {
+      "description": "A path relative to the bundle root. The loader resolves it, symbolic links included, and refuses any path outside the root or that is not a regular file.",
+      "type": "string",
+      "minLength": 1,
+      "maxLength": 255,
+      "pattern": "^(?!/)(?!.*(^|/)\\.\\.(/|$))[A-Za-z0-9._/-]+$"
+    },
+    "MaxTokens": {
+      "description": "Output limit of one call; the loader refuses a value above the catalogue's max_output_tokens for the model.",
+      "type": "integer",
+      "minimum": 1,
+      "maximum": 1000000
+    },
+    "Fallback": {
+      "description": "A declared fallback model: a separate node behind its own gate and reservation (A0007 invariant 4, A0016).",
+      "type": "object",
+      "additionalProperties": false,
+      "required": ["model", "effort", "max_tokens"],
+      "properties": {
+        "model": { "$ref": "#/$defs/ModelId" },
+        "effort": { "$ref": "#/$defs/Effort" },
+        "max_tokens": { "$ref": "#/$defs/MaxTokens" }
+      }
+    },
+    "Expert": {
+      "type": "object",
+      "additionalProperties": false,
+      "required": ["id", "role", "model", "effort", "max_tokens", "prompt_file"],
+      "properties": {
+        "id": { "$ref": "#/$defs/Id" },
+        "role": { "type": "string", "minLength": 1, "maxLength": 200 },
+        "model": { "$ref": "#/$defs/ModelId" },
+        "effort": { "$ref": "#/$defs/Effort" },
+        "max_tokens": { "$ref": "#/$defs/MaxTokens" },
+        "prompt_file": { "$ref": "#/$defs/RelativePath" },
+        "mandatory": { "type": "boolean", "default": false },
+        "fallback": { "$ref": "#/$defs/Fallback" }
+      }
+    },
+    "Consolidator": {
+      "description": "Not selectable by the caller; runs when the review reaches consolidation and its gate passes.",
+      "type": "object",
+      "additionalProperties": false,
+      "required": ["model", "effort", "max_tokens", "prompt_file"],
+      "properties": {
+        "model": { "$ref": "#/$defs/ModelId" },
+        "effort": { "$ref": "#/$defs/Effort" },
+        "max_tokens": { "$ref": "#/$defs/MaxTokens" },
+        "prompt_file": { "$ref": "#/$defs/RelativePath" },
+        "fallback": { "$ref": "#/$defs/Fallback" }
+      }
+    },
+    "Panel": {
+      "type": "object",
+      "additionalProperties": false,
+      "required": ["id", "version", "review_types", "verdict_rule", "quorum", "cost_cap_usd", "experts", "consolidator"],
+      "properties": {
+        "id": { "$ref": "#/$defs/Id" },
+        "version": { "type": "integer", "minimum": 1 },
+        "review_types": {
+          "type": "array",
+          "minItems": 1,
+          "maxItems": 16,
+          "uniqueItems": true,
+          "items": { "type": "string", "pattern": "^[a-z][a-z0-9_]{0,31}$" }
+        },
+        "verdict_rule": {
+          "description": "Id of the versioned verdict rule in src/areopagus/engine/ (A0014 invariant 1).",
+          "const": "a0014@1"
+        },
+        "quorum": {
+          "description": "\"all\" (every expert of the panel) or a number of successful experts; never lowered by a caller's expert selection.",
+          "oneOf": [
+            { "const": "all" },
+            { "type": "integer", "minimum": 1, "maximum": 16 }
+          ]
+        },
+        "cost_cap_usd": { "$ref": "#/$defs/PositiveMoneyAmount" },
+        "experts": {
+          "type": "array",
+          "minItems": 1,
+          "maxItems": 16,
+          "items": { "$ref": "#/$defs/Expert" }
+        },
+        "consolidator": { "$ref": "#/$defs/Consolidator" }
+      }
+    },
+    "Context": {
+      "type": "object",
+      "additionalProperties": false,
+      "required": ["id", "version", "files", "max_bytes"],
+      "properties": {
+        "id": { "$ref": "#/$defs/Id" },
+        "version": { "type": "integer", "minimum": 1 },
+        "files": {
+          "type": "array",
+          "minItems": 1,
+          "maxItems": 256,
+          "uniqueItems": true,
+          "items": { "$ref": "#/$defs/RelativePath" }
+        },
+        "max_bytes": {
+          "description": "The loader refuses a context larger than this, or larger than the server's context limit.",
+          "type": "integer",
+          "minimum": 1,
+          "maximum": 4194304
+        }
+      }
+    }
+  }
+}
diff --git a/api/schemas/model-catalogue.schema.json b/api/schemas/model-catalogue.schema.json
new file mode 100644
index 0000000..68e78b2
--- /dev/null
+++ b/api/schemas/model-catalogue.schema.json
@@ -0,0 +1,111 @@
+{
+  "$schema": "https://json-schema.org/draft/2020-12/schema",
+  "$id": "https://example.invalid/areopagus/schemas/model-catalogue.schema.json",
+  "title": "Areopagus approved model catalogue",
+  "description": "Server configuration owned by the owner, mounted read-only and reloaded like the client file. It is the only authority on allowed models, reservation prices, verified input bounds, output limits, supported efforts and permitted fallbacks (A0014 invariant 3, plan of CVN-N017-EA-S03 section 3.3.7). A bundle references models by id and cannot change any of these values. Rules that JSON Schema cannot express (unique model ids, fallback targets present in the catalogue, input bound required with the real provider, removal refused while an active bundle references a model) are checked by the loader; see documentation/design/areopagus.md.",
+  "type": "object",
+  "additionalProperties": false,
+  "required": ["schema_version", "catalogue_version", "price_version", "models"],
+  "properties": {
+    "schema_version": {
+      "description": "Version of this schema.",
+      "const": 1
+    },
+    "catalogue_version": {
+      "description": "Version of the catalogue, recorded with every reservation.",
+      "$ref": "#/$defs/Version"
+    },
+    "price_version": {
+      "description": "Version of the price table, recorded with every reservation.",
+      "$ref": "#/$defs/Version"
+    },
+    "models": {
+      "type": "array",
+      "minItems": 1,
+      "maxItems": 64,
+      "items": { "$ref": "#/$defs/Model" }
+    }
+  },
+  "$defs": {
+    "Version": {
+      "type": "string",
+      "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"
+    },
+    "ModelId": {
+      "type": "string",
+      "pattern": "^[a-z0-9][a-z0-9.-]{0,127}$"
+    },
+    "Effort": {
+      "type": "string",
+      "enum": ["low", "medium", "high", "xhigh", "max"]
+    },
+    "PositiveMoneyAmount": {
+      "description": "Decimal string, strictly positive, at most six decimals. Every representation of zero is refused.",
+      "type": "string",
+      "pattern": "^(0|[1-9][0-9]{0,5})(\\.[0-9]{1,6})?$",
+      "not": { "pattern": "^0(\\.0{1,6})?$" }
+    },
+    "PositiveDecimal": {
+      "description": "Decimal string, strictly positive, at most six decimals.",
+      "type": "string",
+      "pattern": "^(0|[1-9][0-9]{0,5})(\\.[0-9]{1,6})?$",
+      "not": { "pattern": "^0(\\.0{1,6})?$" }
+    },
+    "Prices": {
+      "description": "Reservation prices in USD per million tokens. No order between them is assumed: the gate reserves every input token at the highest of input, cache_write_5m, cache_write_1h and cache_read, and every output token at output (documentation/design/areopagus.md section 6.3).",
+      "type": "object",
+      "additionalProperties": false,
+      "required": ["input", "output", "cache_write_5m", "cache_write_1h", "cache_read"],
+      "properties": {
+        "input": { "$ref": "#/$defs/PositiveMoneyAmount" },
+        "output": { "$ref": "#/$defs/PositiveMoneyAmount" },
+        "cache_write_5m": { "$ref": "#/$defs/PositiveMoneyAmount" },
+        "cache_write_1h": { "$ref": "#/$defs/PositiveMoneyAmount" },
+        "cache_read": { "$ref": "#/$defs/PositiveMoneyAmount" }
+      }
+    },
+    "InputBound": {
+      "description": "Verified upper bound of input tokens for a rendered request: tokens_per_byte times the request size in bytes, plus overhead_tokens. Established in Story B2 from the provider's documentation (A0014 invariant 3).",
+      "type": "object",
+      "additionalProperties": false,
+      "required": ["tokens_per_byte", "overhead_tokens", "source", "verified_on"],
+      "properties": {
+        "tokens_per_byte": { "$ref": "#/$defs/PositiveDecimal" },
+        "overhead_tokens": { "type": "integer", "minimum": 0, "maximum": 1000000 },
+        "source": { "type": "string", "minLength": 1, "maxLength": 300 },
+        "verified_on": { "type": "string", "format": "date" }
+      }
+    },
+    "Model": {
+      "type": "object",
+      "additionalProperties": false,
+      "required": ["id", "enabled", "prices_usd_per_mtok", "max_output_tokens", "efforts", "fallbacks_permitted"],
+      "properties": {
+        "id": { "$ref": "#/$defs/ModelId" },
+        "enabled": {
+          "description": "false: no new reservation for this model; it stays in the catalogue for history and cost. A model referenced by an active bundle is disabled, never removed.",
+          "type": "boolean"
+        },
+        "prices_usd_per_mtok": { "$ref": "#/$defs/Prices" },
+        "input_bound": {
+          "description": "Required for any paid call: without it the server accepts the model only with the fake provider.",
+          "$ref": "#/$defs/InputBound"
+        },
+        "max_output_tokens": { "type": "integer", "minimum": 1, "maximum": 1000000 },
+        "efforts": {
+          "type": "array",
+          "minItems": 1,
+          "uniqueItems": true,
+          "items": { "$ref": "#/$defs/Effort" }
+        },
+        "fallbacks_permitted": {
+          "description": "Models that a panel may declare as a fallback of this one. Each fallback is a separate node behind its own gate (A0007 invariant 4).",
+          "type": "array",
+          "uniqueItems": true,
+          "maxItems": 8,
+          "items": { "$ref": "#/$defs/ModelId" }
+        }
+      }
+    }
+  }
+}
diff --git a/documentation/adr/A0008-structured-logging-artifact-question-prompt.md b/documentation/adr/A0008-structured-logging-artifact-question-prompt.md
index fdfd7e2..35e1502 100644
--- a/documentation/adr/A0008-structured-logging-artifact-question-prompt.md
+++ b/documentation/adr/A0008-structured-logging-artifact-question-prompt.md
@@ -4,7 +4,7 @@
 **Date**: 2026-12-15
 **Introduced by**: `CVN-N017-EA-S01`
 **Supersedes**: none · **Superseded by**: none
-**History**: New.
+**History**: New. Invariant 3 amended by `CVN-N017-EA-S03`: `review_cancelled` added to the terminal events (owner decision, plan of A3, Q3).

 ## Decision

@@ -14,7 +14,7 @@ One `log_event(name, **fields)` helper emits OpenTelemetry log records (A0013) a

 1. No `print` and no `logging` call in `src/` outside the helper (lint rule). The content-dropping handler is installed on the **root logger**, so every library logger, whatever its name, keeps only the logger name, the level and the exception type: no message, arguments or traceback. Uvicorn runs with that logging configuration and without access logs.
 2. The following are never in a field: an API key, a client key or its hash, an `Authorization` header, the artifact, its title, the question, a prompt, findings text, consolidation text, or `reference` values other than the project label.
-3. Every review emits `review_requested` and a terminal event (`review_completed`, `review_failed`, `review_refused`) with `review_id`, `client_id`, `duration_ms`, `outcome` and, on failure, `code`.
+3. Every review emits `review_requested` and a terminal event (`review_completed`, `review_failed`, `review_cancelled`, `review_refused`) with `review_id`, `client_id`, `duration_ms`, `outcome` and, on failure, `code`.
 4. Start-up emits `server_started` with build SHA, version, auth mode, panel and context versions.
 5. Error events, `problem+json` bodies, span attributes and failure records carry a stable `code` and the exception's type name only, never its message, a validation error's `input`, a provider error body or a traceback. Spans are created only through one helper of this repository, which passes `record_exception=False` and `set_status_on_exception=False` and sets the status description to the code, because OpenTelemetry's span context managers record exceptions by default (B1 verifies the defaults for the pinned version).
 6. Channels outside `logging` are closed at start-up: `logging.captureWarnings(True)`; `sys.excepthook`, `threading.excepthook`, `sys.unraisablehook` and the event loop's exception handler route to `log_event` with the type only; `logging.lastResort` is replaced. A failure before this configuration is in place exits with a fixed message and no traceback.
diff --git a/documentation/adr/A0014-reviews-asynchronous-jobs-deterministic-verdict.md b/documentation/adr/A0014-reviews-asynchronous-jobs-deterministic-verdict.md
index 208580d..a53082e 100644
--- a/documentation/adr/A0014-reviews-asynchronous-jobs-deterministic-verdict.md
+++ b/documentation/adr/A0014-reviews-asynchronous-jobs-deterministic-verdict.md
@@ -4,7 +4,7 @@
 **Date**: 2026-12-15
 **Introduced by**: `CVN-N017-EA-S01`
 **Supersedes**: none · **Superseded by**: none
-**History**: New. Revised in revisions 4, 5 and 6 after the committee and owner reviews.
+**History**: New. Revised in revisions 4, 5 and 6 after the committee and owner reviews. Invariant 3 amended by `CVN-N017-EA-S03`: prices and input bounds come from the approved model catalogue, not from the panel, and no paid call runs without a verified input bound (owner decision, plan of A3, Q5 and D6).

 ## Context

@@ -47,8 +47,8 @@ A review takes minutes and spends money. The verdict must not be the free text o

 1. The verdict is computed by a versioned rule in `src/areopagus/engine/`, in a node that makes no model call, from the experts' structured findings, the consolidated items and their mappings, the quorum, the mandatory experts and the `insufficient_evidence` flag. No model output field is copied into `verdict`. Property: **if any established blocker or `manipulation_attempt` exists, the review is never `PASSED`**. A property-based test (Hypothesis) generates findings, items, mappings, dismissals, quorums, mandatory experts, expert failures, `insufficient_evidence` and adversarial consolidator outputs, and asserts the property and its monotonicity (adding a blocker never improves the verdict). Example tests cover every row of the decision table, and tests of the plumbing check id assignment, state extraction and the export.
 2. Quorum and mandatory experts are panel settings; the default quorum is all experts (framing H4). A failed expert is listed with its code.
-3. Spend is capped by reservation (ledger in A0017). Every model call has an explicit `max_tokens`, and the SDK runs with `max_retries=0` (A0007 invariant 4). Before each call, the gate reserves a worst case: an input bound over the **full rendered provider request** (private prompt, context, delimiters, artifact, expert findings, structured-output schema) plus a fixed provider-overhead margin, plus `max_tokens` of output, at the highest applicable price of the panel's price table (cache writes included). Amounts are `Decimal`; days are UTC; the price-table version is recorded. The reservation is taken atomically against all four caps (`BEGIN IMMEDIATE`) or the review stops with `budget_exceeded`. A reservation is never released because a call timed out, a review failed or the process restarted: when actual usage cannot be established, the full reservation stays charged until reconciled.
-   **The input bound is a B2 exit criterion.** B2 must establish, for each allowed model, a bound documented by the provider or a conservative bound justified by the provider's tokenizer documentation, not only an empirical check on a corpus (which is a test, not a proof). Until a model has such a bound, it is not allowed in a panel with an absolute cap; otherwise the cap is documented as an estimate for that model.
+3. Spend is capped by reservation (ledger in A0017). Every model call has an explicit `max_tokens`, and the SDK runs with `max_retries=0` (A0007 invariant 4). Before each call, the gate reserves a worst case: an input bound over the **full rendered provider request** (private prompt, context, delimiters, artifact, expert findings, structured-output schema) plus a fixed provider-overhead margin, plus `max_tokens` of output, at the highest applicable price of the **approved model catalogue** (cache writes included). The catalogue is server configuration owned by the owner, outside the bundle; a bundle cannot authorise a model, set a price or weaken an input bound. Amounts are `Decimal`; days are UTC; the catalogue and price versions are recorded with each reservation. The reservation is taken atomically against all four caps (`BEGIN IMMEDIATE`) or the review stops with `budget_exceeded`. A reservation is never released because a call timed out, a review failed or the process restarted: when actual usage cannot be established, the full reservation stays charged until reconciled.
+   **The input bound is a B2 exit criterion.** B2 must establish, for each allowed model, a bound documented by the provider or a conservative bound justified by the provider's tokenizer documentation, not only an empirical check on a corpus (which is a test, not a proof). **No paid model call runs without a verified input bound and an approved price**: a model without a bound can run only against the fake provider.
 4. `budget_usd` in a request can lower, never raise, a cap.
 5. `Idempotency-Key` is required on creation (A0017 invariant 4).
 6. No webhook or callback in v1.
diff --git a/documentation/adr/index.md b/documentation/adr/index.md
index 966de86..3d04f76 100644
--- a/documentation/adr/index.md
+++ b/documentation/adr/index.md
@@ -1,6 +1,6 @@
 # Architecture decision records

-One file per decision (A0001). Status `draft` until the PR of Story `CVN-N017-EA-S01` merges, then `active`. A0009 invariant 1 was amended in wording by `CVN-N017-EA-S02` (example environment file renamed `env.example`).
+One file per decision (A0001). Status `draft` until the PR of Story `CVN-N017-EA-S01` merges, then `active`. A0009 invariant 1 was amended in wording by `CVN-N017-EA-S02` (example environment file renamed `env.example`). A0008 invariant 3 (`review_cancelled` terminal event) and A0014 invariant 3 (prices and input bounds from the approved model catalogue; no paid call without a verified input bound) were amended by `CVN-N017-EA-S03`.
 CI checks that this list equals the set of `A*.md` files (`adr_index`); a PR that changes an ADR also changes this index and `documentation/process/COMMITTEE_CONTEXT.md` (G4).

 | ADR | Title | Status |
diff --git a/documentation/design/areopagus.md b/documentation/design/areopagus.md
new file mode 100644
index 0000000..ce63137
--- /dev/null
+++ b/documentation/design/areopagus.md
@@ -0,0 +1,537 @@
+# Areopagus — design document
+
+**Status**: written by Story `CVN-N017-EA-S03` (plan `documentation/reviews/2026-12-23-CVN-N017-EA-S03-design-api-contract-plan.md`, verdict `PASSED`, session `e1075af4`). No code implements it yet; Epic B does.
+
+This document holds the patterns, versions, parameters and names that the ADRs leave open (A1 plan §11, O-5.2). The ADRs in `documentation/adr/` hold the decisions; where this document and an ADR disagree, the ADR prevails and this document is corrected. The contracts are:
+
+- `api/openapi.yaml`: the HTTP contract (OpenAPI 3.1.2);
+- `api/schemas/bundle.schema.json`: the bundle manifest (JSON Schema 2020-12);
+- `api/schemas/model-catalogue.schema.json`: the approved model catalogue (JSON Schema 2020-12).
+
+Paths and guardrail rules live only in `.github/guardrails/policy.toml`.
+
+## 1. Overview
+
+```text
+client ──HTTPS──▶ ingress ──▶ FastAPI on uvicorn (one pod, one replica)
+                                 │ global middleware: authentication, scope, rate limit
+                                 │ routes: validation, idempotency, admission
+                                 ▼
+                     SQLite (admission queue, reviews, spend ledger, outbox)
+                                 ▲
+                                 │ worker: one LangGraph run per review
+                                 ▼
+gate → expert × N (Send) → screen → gate → consolidate → screen → verdict → record
+                                 │
+                     ChatAnthropic → egress transport (request check, dispatch intent) → model API
+```
+
+Telemetry goes only through `log_event` to the OTLP collector (A0008, A0013). Nothing else leaves the pod.
+
+## 2. HTTP layer
+
+### 2.1 FastAPI conditions (framing §4.1)
+
+| Condition | Pattern | Checked by |
+|---|---|---|
+| No generated contract or docs | `FastAPI(openapi_url=None, docs_url=None, redoc_url=None)`; `/openapi.json`, `/docs`, `/redoc` answer `404 not_found` | Contract test (B1) |
+| Every error is `problem+json` | Handlers registered for `RequestValidationError` and Starlette's `HTTPException`, plus a catch-all for `Exception`; each builds the `Problem` of the contract | Contract test (B1) |
+| Unknown fields refused | Every Pydantic request model has `model_config = ConfigDict(extra="forbid")` | Unit and contract tests (B1) |
+| Authentication before routing | One pure ASGI middleware, outermost, enforcing steps 1–4 of §2.3; it writes its own `problem+json` responses because it runs before FastAPI's exception handlers | Contract test (B1); stop rule in the plan (§2) if a middleware does not run for unknown paths |
+| Responses tested against the contract | Contract tests validate every response of the running server against `api/openapi.yaml` | Contract tests (B1–B5) |
+
+A validation error is translated to `400 invalid_request` with a `reason` (`unknown_field`, `wrong_type`, `missing_field`, `invalid_value`) and, for a declared property only, a `field` JSON Pointer built from the model, never from the error's `loc` or `input`. Pydantic errors quote the input (`input_value`), so nothing of the error object reaches the response or the telemetry except its type name (A0008 invariant 5).
+
+### 2.2 Authentication and scopes
+
+- Header `Authorization: Bearer areo_<client>_<secret>`. A malformed key is refused before hashing. The SHA-256 of the full key is compared in constant time with the stored hashes (A0004).
+- A `401` carries `WWW-Authenticate: Bearer realm="areopagus"`, without error description.
+- Scopes: `reviews:create` (create, estimate), `reviews:read` (own reviews), `reviews:read_all` (every read of `reviews:read`, on every client's reviews; no create, no cancel), `reviews:cancel` (own reviews only), `catalog:read` (panels, contexts).
+- A review of another client, for a client without `reviews:read_all`, is `404 not_found`.
+
+### 2.3 Order of checks
+
+On `POST /v1/reviews`, the first failure answers:
+
+1. Authentication (`401 unauthenticated`).
+2. Route and method (`404 not_found`, `405 method_not_allowed` with `Allow`).
+3. Scope (`403 forbidden`).
+4. Rate limit (`429 rate_limited`, `Retry-After`).
+5. Media type (`415 unsupported_media_type`).
+6. Body size: 300 KiB (`413 payload_too_large`).
+7. `Idempotency-Key` presence and form (`400 idempotency_key_missing`, `idempotency_key_invalid`).
+8. Structural validation against the contract only, independent of the bundle and the catalogue: schema, field limits, no duplicate in `experts` (`400`, `413`); then canonicalisation of the body.
+9. Idempotency lookup: replay `200`, or `409 idempotency_conflict`.
+10. Validation against mutable configuration: panel, context, `type` in the panel's review types, expert selection (`400 invalid_request`, `400 invalid_expert_selection`).
+11. Observability state (`503 observability_unavailable`).
+12. Spend state (`503 spend_reconciliation_required`).
+13. Pre-flight scan (`422 artifact_rejected` with `category`).
+14. Estimate against the four caps (`422 request_budget_exceeded`, `422 panel_budget_exceeded`, `429 client_budget_exceeded`, `503 service_budget_exceeded`).
+15. Atomic admission, one `BEGIN IMMEDIATE` transaction: the key is checked again first (a concurrent identical request committed meanwhile gives the replay `200`; a different body gives `409`), then capacity (`503 queue_full`), then the key insert and the review creation (A0017 invariant 4).
+16. `202`, then the worker is notified.
+
+The idempotency lookup comes after structural validation and canonicalisation, and before any validation against mutable panel, context, bundle or catalogue configuration. A replay of an admitted request is independent of later configuration changes. Other endpoints apply the steps among 1–8 and 10 that concern them. Steps 1–4 run in the middleware. Step 2 comes after step 1 on purpose: an unauthenticated caller learns nothing about which paths exist.
+
+### 2.4 Headers
+
+| Header | Where |
+|---|---|
+| `Cache-Control: no-store` | Every `/v1/*` response |
+| `X-Request-Id` | Every response; equal to the problem's `request_id` |
+| `Location: /v1/reviews/{review_id}` | `202` and replay `200` of `POST /v1/reviews` |
+| `Retry-After` (seconds) | `429` and `503` when the delay is known; for daily caps, the seconds to the next UTC midnight |
+| `WWW-Authenticate` | Every `401` |
+| `Allow` | Every `405` |
+| `Content-Type: application/problem+json` | Every error |
+
+### 2.5 Errors
+
+The codes, statuses and members are in the `Problem` schema of the contract. `type` is `https://example.invalid/problems/<code>`, an identifier, not a link to fetch. There is no `detail` member. `field` is a JSON Pointer to a property declared by the contract, built from the schema; an unknown property gives `reason: unknown_field` without `field`, because a property name is caller-controlled. There is no `402`: RFC 9110 reserves it.
+
+### 2.6 Pagination
+
+Keyset on (`created_at` descending, `review_id`). The cursor is opaque (an authenticated, encoded position), bound to the client and the filters, valid for 24 hours. A cursor reused with other filters, by another client, or after expiry is `400 invalid_cursor`. A new review never shifts a page already served. `limit` 1–100, default 20; `next_cursor` is absent on the last page.
+
+## 3. Requests
+
+### 3.1 Body and limits
+
+As `ReviewRequest` in the contract. Limits (framing H2, A0015 invariant 6), checked before the scan: artifact content ≤ 256 KiB in UTF-8 bytes, question ≤ 8 KiB in bytes, title ≤ 200 characters, body ≤ 300 KiB. A `json` artifact must parse; it is then passed to the models as delimited data like any format.
+
+### 3.2 Expert selection
+
+1. A selection only narrows the set of experts that run. It never changes the panel's quorum, its mandatory experts or its verdict rule; the verdict rule reads the panel's values.
+2. A valid selection has no duplicate id, names only experts of the panel, includes every mandatory expert, and has at least the panel's quorum of experts.
+3. With `quorum: "all"`, the only valid selection is the whole panel. Omitting `experts` selects the whole panel.
+4. An invalid selection is `400 invalid_expert_selection` with `reason` (`duplicate`, `unknown_expert`, `mandatory_missing`, `below_quorum`), never the id. Duplicates are found at step 8 (schema `uniqueItems`); the other rules at step 10.
+5. The consolidator is not caller-selectable. It runs whenever the review reaches the consolidation stage and its gate passes; it does not run when no expert succeeded, after a cancel, or when a gate refuses.
+6. The result and the export record the selection (`experts_used`).
+
+### 3.3 Idempotency
+
+| Situation | Response |
+|---|---|
+| New key | Admission; `202 ReviewAccepted`, `Location` |
+| Same key, same canonical body, any status | `200 ReviewAccepted` with the current status, `Location`; no new reservation or run; event `idempotency_replayed` |
+| Same key, different canonical body | `409 idempotency_conflict`; event `idempotency_conflict` |
+| Request refused before admission | The key stays unused |
+| Two identical submissions at once | One review; the other gets the replay `200` (step 15) |
+| Panel, context, bundle or catalogue changed or removed since admission | The replay returns the existing review, bound to the versions recorded at admission |
+
+The key is scoped to the client. Canonical body: JSON with keys sorted, no insignificant whitespace, UTF-8. The key expires 24 hours after its review reaches a final status (A0017 invariant 4). The draft `draft-ietf-httpapi-idempotency-key-header-09` suggests `422` for a key reused with another payload; Areopagus answers `409`, as A0017 decides (plan Q2).
+
+Acceptance (B5): a replay after the panel was removed from the bundle and the catalogue changed returns the existing review, with no new admission, reservation or model call.
+
+### 3.4 Estimates
+
+`POST /v1/estimates` takes the review body, applies steps 1–8 and 10, and computes `low_usd` (every expert and the consolidator at the input bound only, no output) and `high_usd` (the worst case the gates would reserve: input bound plus `max_tokens` at the highest applicable price, for every node including declared fallbacks). No review, no reservation, no scan, no model call, no provider token counting (plan D4).
+
+## 4. Review lifecycle
+
+### 4.1 States
+
+`status`: `queued → running → completed | failed | cancelled`, and `queued → failed | cancelled` (A0014). A refused request creates no review (plan D2).
+
+| `status` | `verdict` | `failure` | `cancel_requested` | `cancellation_reason` |
+|---|---|---|---|---|
+| `queued` | forbidden | forbidden | `false` | forbidden |
+| `running` | forbidden | forbidden | `true` or `false` | forbidden |
+| `completed` | required | forbidden | absent | forbidden |
+| `failed` | forbidden | required | absent | forbidden |
+| `cancelled` | forbidden | forbidden | absent | required, `client_request` |
+
+The same constraints apply to `Review` and `ReviewSummary`, which both carry `cancellation_reason`. Code enums (contract): `ReviewFailureCode`, `ExpertFailureCode`, `AttemptOutcome`, `CancellationReason`. A cancelled review has no `failure`; a call in flight at the cancel keeps its own `AttemptOutcome`.
+
+### 4.2 Cancellation
+
+| State when `:cancel` arrives | Effect | HTTP |
+|---|---|---|
+| `queued` | Conditional update to `cancelled`; terminal event `review_cancelled` | `200` (`cancelled`) |
+| `running` | `cancel_requested` set; the run stops at the next node boundary; event `review_cancel_requested` | `202` (`running`, `cancel_requested: true`) |
+| `running`, already requested | No change | `202` |
+| `cancelled`, `completed`, `failed` | No change | `200` with the final status (A0014) |
+| Another client's review, or absent | — | `404 not_found` |
+
+- The final status is written by one conditional update (`… WHERE status IN ('queued', 'running')`). The first committed final status wins, cancel or completion; only the winner writes the terminal event to the outbox.
+- A cancel never starts a model call: the gate checks `cancel_requested` before every reservation.
+- A cancel never releases a reservation in `DISPATCH_INTENT`. A call in flight is waited for up to its timeout; its row becomes `SETTLED` or `UNKNOWN`, and its cost is part of the cancelled review's cost.
+- A cancel never overwrites a final result.
+
+### 4.3 Terminal events: outbox
+
+The conditional update guarantees one terminal state. Delivery of the terminal event is guaranteed at least once by an outbox in SQLite:
+
+1. The finalisation transaction inserts the terminal event (`review_completed`, `review_failed`, `review_cancelled`) in table `outbox` with `event_id` = `<review_id>:<event name>`, in the same transaction as the final status.
+2. The emitter exports it; when the collector accepts the export, the row is marked delivered.
+3. At start-up and every export interval, undelivered rows are exported again.
+4. The event carries `event_id`; dashboards and consumers count distinct `event_id`.
+
+`review_refused` has no stored review and is emitted directly. Non-terminal events use A0013's in-memory buffering and can be lost in a crash: a recorded residual.
+
+Tests (B3): a crash after the final commit and before the export finds the event exported once at restart; a crash after the collector accepted the event and before the delivered mark was persisted re-exports it at restart with the same `event_id`, and the dashboard query counts one logical event.
+
+### 4.4 Start-up recovery
+
+`queued` and `running` reviews become `failed`, code `interrupted`, with their charged cost (A0007 invariant 5). Ledger recovery follows A0017 invariant 2. Undelivered outbox rows are exported. The spend state is read from the store.
+
+## 5. Verdict
+
+The rule `a0014@1` (A0014) runs in the `verdict` node, which makes no model call. Decision table, one table-driven test per row (B3):
+
+| Test id | Situation | Result |
+|---|---|---|
+| V01 | No expert succeeds | `failed` `no_expert_succeeded`, no verdict |
+| V02 | Consolidator fails, an established blocker or `manipulation_attempt` exists | `REJECTED` |
+| V03 | Consolidator fails, no blocker and no `manipulation_attempt` | `failed` `consolidator_failed`, no verdict |
+| V04 | An expert reports `manipulation_attempt` | `REJECTED` |
+| V05 | An established blocker covered by a lower-severity item, not dismissed | `REJECTED` |
+| V06 | An established blocker both covered and dismissed | `REJECTED` |
+| V07 | An established blocker validly dismissed, no other blocker | `INCONCLUSIVE` |
+| V08 | Quorum not reached, an established blocker | `REJECTED` |
+| V09 | Quorum not reached, no blocker | `INCONCLUSIVE` |
+| V10 | A mandatory expert failed, no blocker | `INCONCLUSIVE` |
+| V11 | An expert's output rejected by the screen | That expert `failed` `output_rejected`, counted against the quorum |
+| V12 | Quorum reached, a non-mandatory expert failed, no blocker | Verdict computed, the failure listed; event `review_degraded` |
+| V13 | Invalid expert selection (§3.2) | Refused before admission, `400 invalid_expert_selection`; no review |
+| V14 | Every expert succeeds, quorum reached, the consolidator succeeds; no blocker, no `manipulation_attempt`, no mapping defect, `insufficient_evidence` false | `PASSED` |
+| V15 | The consolidator returns an item of severity `blocker` that no expert raised | `REJECTED` |
+| V16 | The consolidator reports `insufficient_evidence`, no blocker | `INCONCLUSIVE` |
+| V17 | A mapping defect that involves no established blocker (for example an unknown id), no blocker | `INCONCLUSIVE` |
+| V18 | A mapping defect that involves an established blocker (for example a dismissal of an established blocker without a reason, `dismissal_without_reason`) | `REJECTED` |
+| V19 | An established blocker neither covered nor dismissed (`blocker_unmapped`) | `REJECTED` |
+
+Rows V01–V12 reproduce A0014's normative table; V14–V19 make explicit outcomes of A0014's verdict rule (steps 1 to 3) that the table leaves implicit. Every row that ends `completed` (V02, V04–V10, V12, V14–V19) must produce a valid `Review`, `Record` and `committee-session` export (§13); the B3 test of each row validates all three against the contract, V02 included with a consolidator timeout (no provider response, unknown usage) and with a `manipulation_attempt` and no consolidator response.
+
+With the verdict the rule stores `verdict_reason` (`VerdictReason`, required for `completed`, forbidden otherwise): the first condition, in the rule's order, that decided it. `REJECTED`: `manipulation_attempt`, `blocker_item`, `established_blocker_not_dismissed`, `mapping_defect_on_blocker`, `consolidator_failed_with_blocker`. `INCONCLUSIVE`: `quorum_not_reached`, `mandatory_expert_failed`, `insufficient_evidence`, `blocker_dismissed`, `mapping_defect`. `PASSED`: `no_defect`. Each row's test asserts the reason too.
+
+Quorum and mandatory experts are always the panel's (§3.2). Property tests (Hypothesis): no `PASSED` when an established blocker or a `manipulation_attempt` exists; adding a blocker never improves the verdict.
+
+## 6. Money and spend
+
+### 6.1 Types and rounding
+
+- `MoneyAmount`: decimal string ≥ 0, at most six decimals. Costs, estimates, remaining budgets.
+- `PositiveMoneyAmount`: the same pattern, and every representation of zero refused (`"0"`, `"0.0"`, …, `"0.000000"`). `budget_usd`, caps, prices.
+- Arithmetic in `Decimal` at full precision; every amount reserved or charged is rounded up to 0.000001 USD (`ROUND_CEILING`).
+
+### 6.2 Caps
+
+Four caps, the lowest wins (A0014): the request's `budget_usd`, the panel's `cost_cap_usd` (≤ the server's maximum panel cap), the client's daily cap, the service's daily cap. Days are UTC. Daily spend is the sum of `charged_usd` of `RESERVED`, `DISPATCH_INTENT`, `SETTLED` and `UNKNOWN` rows of the day (A0017 invariant 2).
+
+### 6.3 Reservation formula
+
+For each model call, the gate reserves, with the catalogue version in force:
+
+```text
+input_tokens_bound = ceil(tokens_per_byte × bytes(full rendered request)) + overhead_tokens
+max_input_price    = max(input, cache_write_5m, cache_write_1h, cache_read)
+reserved_usd       = ceil6( input_tokens_bound × max_input_price / 1e6
+                          + max_tokens × output / 1e6 )
+```
+
+Every input token is reserved at the highest of the four input prices, because the catalogue imposes no order between them and the provider decides which tokens are read from or written to the cache. Output, thinking included, is bounded by `max_tokens`. Property (B3, Hypothesis): for every catalogue the schema accepts and every usage within the bounds (`input + cache_read + cache_write ≤ input_tokens_bound`, `output ≤ max_tokens`), `reserved_usd ≥ actual_usd`; a usage beyond the bounds is a level-3 divergence (§7.4), not a normal run. Regression example: prices input 2, output 1, cache write 5 min 3, cache write 1 h 4, cache read 5 (USD per million tokens), 100 000 input tokens read from the cache and no output: actual 0.50, reserved 0.50 (a reservation that ignored `cache_read` would give 0.40).
+
+The full rendered request is the private prompt, the context, the delimiters, the artifact, the question, expert findings for the consolidator, and the structured-output schema (A0014 invariant 3). The reservation is taken against the four caps in one `BEGIN IMMEDIATE` transaction, or the expert or review stops with `budget_exceeded`.
+
+### 6.4 Reserved, actual and charged
+
+Each attempt records:
+
+| Field | Meaning |
+|---|---|
+| `reserved_usd` | The worst case reserved by the gate |
+| `actual_usd` | Cost from the provider's usage at the catalogue price; `null` when the usage is unknown |
+| `charged_usd` | Held against the caps: `actual_usd` on a normal settlement; the higher of reserved and actual on `model_mismatch`; `reserved_usd` when the usage is unknown |
+| `reconciliation_status` | `not_needed`, `pending`, `reconciled` |
+| `usage` | The provider's token counts; `null` when the usage is unknown (no response, or a response without usage) |
+| `attempt_id` | The ledger row's opaque id (UUID), exposed in `ModelCall` and carried by the reservation events, so that the record, the ledger and the events can be reconciled |
+
+Aggregation for a review: `reserved_usd` and `charged_usd` are summed; `actual_usd` is the sum only when every attempt has a known actual cost, and `null` otherwise; `reconciliation_status` takes the highest priority present (`pending` over `reconciled` over `not_needed`), never a sum; `usage` is the sum of the attempts' usage when every attempt's usage is known, and `null` otherwise, like `actual_usd`. No token count is estimated. Dashboards show actual and charged amounts separately.
+
+### 6.5 Spend state
+
+`OK` or `RECONCILIATION_REQUIRED`, stored, so it survives a restart. It enters `RECONCILIATION_REQUIRED` on a level-3 divergence (§7.4). In that state no new model call starts, running reviews stop at their next gate with `spend_reconciliation_required`, `POST /v1/reviews` answers `503 spend_reconciliation_required`, and reads stay available. The owner clears it through configuration after reconciling against the provider's usage report (runbook, C1); no HTTP path does it (A0004 invariant 5). Event `reservation_reconciled`.
+
+## 7. Model calls
+
+### 7.1 Client construction
+
+Only `src/areopagus/model/` imports `langchain_anthropic` or `anthropic` (A0002). The client is built as:
+
+```python
+ChatAnthropic(
+    model=<model of the node>,          # from the bundle, checked against the catalogue
+    max_tokens=<max_tokens of the node>,
+    max_retries=0,                       # A0007 invariant 4
+    http_client=<egress sync client>,    # src/areopagus/egress/, trust_env=False
+    http_async_client=<egress async client>,
+    api_key=<read from the mounted file>,
+)
+structured = client.with_structured_output(<Pydantic schema>, method="json_schema", include_raw=True)
+```
+
+`method="json_schema"` is required: the default `function_calling` uses a forced tool call, which A0016 invariant 1 forbids. No `betas`, no `model_kwargs` in v1.
+
+### 7.2 Level 1: names banned in code
+
+An AST check (from B2) refuses in `src/`: `fallbacks`; any string starting with `server-side-fallback-`; `BetaRefusalFallbackMiddleware`; `BetaFallbackState`; `with_retry`; `with_fallbacks`; `RetryPolicy` and the keyword `retry_policy`; `ChatAnthropic(...)` with `max_retries` other than `0`; `with_structured_output(...)` without `method="json_schema"`; any of these names as a key of `model_kwargs` or as a keyword argument. The "resumable messages" resume token is added under the name B2 finds.
+
+### 7.3 Level 2: the final HTTP request
+
+The `httpx` transport of `src/areopagus/egress/` receives each attempt's binding from the gate: `attempt_id`, model, `max_tokens`, catalogue and price versions. Before any byte is sent, after LangChain and the SDK have built the request, it refuses unless:
+
+- the host is the provider's API, the method `POST`, the path the Messages path;
+- the JSON body has only keys of the allow list: `model`, `max_tokens`, `messages`, `system`, `output_config`, `thinking`, `metadata`, `stream` (checked against the pinned SDK in B2; a key the SDK always sends is added only by a reviewed change of this list);
+- `model` and `max_tokens` equal the binding;
+- the `anthropic-beta` header holds only allowed betas; the list is empty in v1;
+- no `tools`, no `tool_choice`, no `fallbacks`;
+- the attempt's ledger row is still `RESERVED`.
+
+Then the transport performs `RESERVED → DISPATCH_INTENT` as one conditional update (`UPDATE ledger SET state = 'DISPATCH_INTENT' … WHERE attempt_id = ? AND state = 'RESERVED'`), committed before sending. Only the request whose update changed one row sends. Every other request for the attempt (concurrent duplicate, SDK retry, middleware retry, request after a timeout or after settlement) finds no `RESERVED` row and is refused without touching the ledger.
+
+| Situation | Ledger |
+|---|---|
+| First request refused by a check, before any dispatch intent | `RESERVED → RELEASED`; expert `request_rejected`; event `request_rejected` |
+| Duplicate request refused after the dispatch intent | No change to the attempt's row |
+| Valid response to the first request | `DISPATCH_INTENT → SETTLED` |
+| Usage of the first request never received | `DISPATCH_INTENT → UNKNOWN` |
+| Attempt already `SETTLED`, `RELEASED` or `UNKNOWN` | No transition |
+
+Invariant: **at most one provider request per attempt**, exactly one once the send has started. A crash after the dispatch intent and before the send leaves zero requests and an `UNKNOWN` row after recovery (conservative, A0017).
+
+Tests (B2), on the fake provider: two concurrent requests for one attempt; a second request after a timeout of the first; a second request after settlement; a crash after `DISPATCH_INTENT` and before the response. In each case at most one request reaches the fake provider, and the duplicate leaves the first request's ledger state unchanged.
+
+### 7.4 Level 3: the response
+
+The model node checks that the returned `model` equals the binding, that no content block has type `fallback`, and that `usage.iterations` holds only the expected message. On a divergence: the expert fails `model_mismatch`; `charged_usd` is the higher of the reservation and the actual cost at the actual model's catalogue price, or the reservation with `UNKNOWN` if that price or the usage is missing; a charge above the reservation counts against the daily caps even beyond them and emits `cap_overrun`; the spend state becomes `RECONCILIATION_REQUIRED` (§6.5).
+
+Tests: B2 (substituted model, `fallback` block, extra iteration, on the fake provider); B3 (settlement above the reservation, `cap_overrun`, `RECONCILIATION_REQUIRED` across a restart).
+
+### 7.5 Refusals, truncation, errors
+
+`stop_reason: refusal` (HTTP 200) → `provider_refusal`; `stop_reason: max_tokens` → `output_truncated`; an output that does not validate → `output_invalid`, never repaired (A0007); an HTTP error → `provider_error`; a timeout → `timeout`. None is retried. A fallback declared by the panel is a separate node behind its own gate and reservation (A0007 invariant 4), recorded in `models[].fallback_used`.
+
+## 8. Model catalogue and bundle
+
+### 8.1 Authority
+
+| Data | Authority |
+|---|---|
+| Allowed models, reservation prices, verified input bounds, output limits, supported efforts, permitted fallback pairs | Approved model catalogue (server configuration, owner) |
+| Service daily cap, maximum panel cap, context size limit | Server configuration |
+| Panel composition, mandatory experts, quorum, verdict rule id, model per node (from the catalogue), effort, `max_tokens`, panel cap | Bundle |
+| Prompts, contexts, canaries | Bundle (private) |
+
+A bundle cannot authorise a model, set or lower a price, or weaken an input bound (A0014 invariant 3, amended by A3). No paid call runs without a verified input bound and an approved price: a catalogue entry without `input_bound` is accepted only with `provider: fake`.
+
+### 8.2 Disable versus remove
+
+A model is disabled with `enabled: false`: it stays in the catalogue for history and cost, and the gate refuses any new reservation for it (`model_not_allowed`). Removing a model is refused while an active bundle references it; the reloaded catalogue is rejected (`catalogue_rejected`) and the previous one stays in force.
+
+### 8.3 Reload
+
+The bundle is loaded at start-up only in v1. The catalogue is reloaded like the client file (A0004 invariant 5): a valid new file is applied; an invalid one is refused with an event and the previous one stays.
+
+| Element | Rule for a running review |
+|---|---|
+| Panel composition, prompts, context, verdict rule, bundle version | Fixed at admission |
+| Model authorisation (`enabled`, presence) | Checked again by the gate before each reservation |
+| Prices and input bound | Those of the catalogue version in force at reservation |
+| Reservations already made | Never rewritten; each attempt keeps its catalogue and price versions |
+
+### 8.4 Loader invariants (B1)
+
+| Invariant | Schema | Loader |
+|---|:---:|:---:|
+| Types, formats, enums, numeric bounds, required fields | ✓ | |
+| No additional properties | ✓ | |
+| Consolidator fully defined | ✓ | ✓ |
+| Ids unique per collection (panels, experts in a panel, contexts, catalogue models) | | ✓ |
+| Expert, consolidator and fallback models present in the catalogue | | ✓ |
+| Fallback pair permitted by the catalogue | | ✓ |
+| Quorum ≤ number of experts | | ✓ |
+| `max_tokens` ≤ the catalogue's `max_output_tokens` | | ✓ |
+| Effort supported by the model | | ✓ |
+| Panel cap ≤ the server's maximum panel cap | | ✓ |
+| File paths relative, resolved with symbolic links inside the bundle root, regular files | | ✓ |
+| Exactly one canary line per prompt file, at least 128 random bits, canaries distinct | | ✓ |
+| Context size ≤ `max_bytes` ≤ the server's limit | | ✓ |
+| Input bound present for every model, unless `provider: fake` | | ✓ |
+
+A refused bundle or catalogue emits `bundle_rejected` or `catalogue_rejected` with a code and the failed rule, never the value. A refused bundle at start-up stops the process (A0005 invariant 2).
+
+### 8.5 Canaries
+
+The manifest holds no canary. Each prompt file carries exactly one line `areopagus-canary: <value>` (value: at least 32 hex characters from a cryptographic generator, generated in the private bundle repository). The loader extracts the canaries and leaves the line in the prompt, so a model that quotes its instructions quotes the canary too. Outputs containing a canary or a long verbatim span of a prompt fail with `output_rejected` (A0005 invariant 6, A0015 invariant 10).
+
+## 9. Observability
+
+### 9.1 Events
+
+The events required by the ADRs are in `observability/README.md`, which also lists those named here. Telemetry labels stay low-cardinality: the collector promotes only `service_name` and `event` to Loki labels; `review_id`, `client_id` and other fields stay in the record body, and no metric is labelled with a review id.
+
+| Event | When | Fields |
+|---|---|---|
+| `client_file_reloaded`, `client_file_refused` | A client file is applied or refused (A0004 inv. 5) | `outcome`, client count, `code` |
+| `catalogue_reloaded`, `catalogue_rejected`, `bundle_rejected` | The catalogue or bundle is applied or refused | `code`, failed rule |
+| `store_unavailable` | Admissions stop (A0017 inv. 7) | `code` |
+| `retention_purged` | A purge run ends (A0017 inv. 5) | counts per class |
+| `backup_completed`, `backup_failed` | The daily backup ends (A0017 inv. 6) | `duration_ms`, `code` |
+| `ledger_recovered` | Start-up recovery of the ledger (A0017 inv. 2) | counts per transition |
+| `reservation_created`, `reservation_settled`, `reservation_released`, `reservation_unknown`, `reservation_reconciled` | Each ledger transition | `review_id`, `attempt_id`, `expert`, `model`, `cost_usd`, `code` |
+| `request_rejected` | Level 2 refuses a request | `expert`, `model`, rule |
+| `model_mismatch`, `cap_overrun`, `spend_reconciliation_required` | §7.4, §6.5 | `expert`, `model` (bound), `cost_usd` |
+| `idempotency_replayed`, `idempotency_conflict` | §3.3 | `client_id`, `review_id` |
+| `review_cancel_requested` | Cancel accepted for a running review | `review_id`, `client_id` |
+| `review_cancelled` | Terminal: `cancelled` (A0008 inv. 3, amended) | `review_id`, `client_id`, `duration_ms`, `cost_usd`, `outcome`, `event_id` |
+| `review_degraded` | Quorum reached with a non-mandatory expert failed | `review_id`, failed count |
+| `rate_limited` | A client rate limit refused a request | `client_id` |
+
+Terminal events carry `event_id` (§4.3).
+
+### 9.2 Sentinel test paths (A0008 invariant 7)
+
+The sentinel is in every caller-controlled field and in the fake provider's error bodies and outputs. The test forces each path and asserts that the sentinel appears nowhere in the in-memory exporter, stdout, stderr, response bodies, or the failure fields of stored records.
+
+| # | Path |
+|---|---|
+| S01 | Unknown property |
+| S02 | Unknown property whose name contains the sentinel |
+| S03 | Wrong type |
+| S04 | Each size limit |
+| S05 | Invalid path parameter |
+| S06 | Invalid query parameter |
+| S07 | Missing and invalid `Idempotency-Key`, and a key containing the sentinel |
+| S08 | Malformed, unknown and disabled client key |
+| S09 | Missing scope |
+| S10 | Invalid expert selection naming the sentinel as an expert |
+| S11 | Invalid cursor holding the sentinel |
+| S12 | Scan refusal of each category |
+| S13 | Each budget refusal |
+| S14 | Rate limit |
+| S15 | `queue_full` |
+| S16 | `observability_unavailable` at admission and between calls |
+| S17 | `idempotency_conflict` |
+| S18 | Replay |
+| S19 | Provider 4xx and 5xx with the sentinel in the body |
+| S20 | Provider timeout |
+| S21 | `refusal` with the sentinel in `stop_details` |
+| S22 | Truncated output |
+| S23 | Invalid structured output quoting the sentinel |
+| S24 | Output screen rejection by canary |
+| S25 | Consolidator failure |
+| S26 | Each mapping defect |
+| S27 | `request_rejected` |
+| S28 | `model_mismatch`, `cap_overrun`, `spend_reconciliation_required` |
+| S29 | Failure of `record` |
+| S30 | Failure of each ledger write and of reconciliation |
+| S31 | Failure in each non-model node |
+| S32 | Cancellation of a queued and of a running review |
+| S33 | Start-up recovery of `queued` and `running` reviews |
+| S34 | Client-file reload refused |
+| S35 | Bundle and catalogue load refused, with the sentinel in a prompt file and in a manifest value |
+| S36 | OTLP export failure |
+| S37 | An unhandled exception in a route |
+| S38 | Each record format of a review holding the sentinel (failure fields only; content tables hold content by design) |
+| S39 | A record after content purge: no content field at any depth (`artifact`, `question`, `findings[].assessment`, item `title` and `detail`, blocker `title` and `rationale`, consolidation `summary` and `disagreements`, dismissal `reason`), in `json`; `markdown` and `committee-session` answer `410` |
+
+## 10. Store
+
+One SQLite database through `sqlite3`, WAL, explicit `busy_timeout`, one connection owned by `src/areopagus/store/` (A0017). Tables (B3 fixes columns and indexes):
+
+| Table | Content |
+|---|---|
+| `schema_version` | Applied migrations |
+| `reviews` | One row per review: ids, client, status, verdict, failure, cancel flag, versions, timings, `content_purged_at` |
+| `review_content` | Artifact, title, question, findings, consolidation text (purged after retention) |
+| `idempotency_keys` | `(client_id, key)` unique, canonical body digest, review id, expiry |
+| `ledger` | One row per attempt: state, reserved, actual, charged, reconciliation status, catalogue and price versions, model bound and returned |
+| `outbox` | Terminal events: `event_id`, payload without content, delivered flag |
+| `service_state` | Spend state, store state |
+
+Purge removes every content field at once, at every depth (S39), and sets `content_purged_at` on the review; the contract refuses a purged `Record` that still carries one. Retention (A0017 invariant 5): content 90 days; verdict, counts, categories, costs, metrics and versions two years; idempotency keys as §3.3; backups 30 days.
+
+## 11. Configuration
+
+Runtime configuration, read and validated at start-up (A0007 invariant 1). Names are fixed by B1; the initial defaults below are configurable.
+
+| Setting | Initial default |
+|---|---|
+| Model call timeout | 300 s |
+| Review total timeout | 1800 s |
+| OTLP export interval | 10 s |
+| Observability grace period (`DEGRADED` → `UNAVAILABLE`) | 60 s |
+| In-memory event buffer in `DEGRADED` | 10 000 events |
+| Heartbeat interval | 60 s |
+| Queue capacity (`queued` reviews) | 20 |
+| `max_concurrency` of expert nodes | 4 (B3 verifies the mechanism) |
+| Client rate limit (from the client file) | 60 requests per minute |
+| Service daily cap, maximum panel cap | Required, no default |
+| Context size limit | 1 MiB |
+| Retention: content, metadata, backups | 90 days, 730 days, 30 days |
+| SQLite `busy_timeout` | 5000 ms |
+| Provider mode | `real` or `fake`; `fake` only in tests and development |
+
+Secrets are files (A0003 invariant 5): provider key, client file, forbidden-strings list, backup encryption key, collector credentials (A0013 invariant 9).
+
+## 12. Versions to pin
+
+Recorded on 2026-12-23 for information; B1 and B2 check them again on PyPI and pin exact versions (A0006).
+
+| Package | Latest on 2026-12-23 | Pinned in |
+|---|---|---|
+| `fastapi` | 0.168.4 | B1 |
+| `langchain-anthropic` | 1.9.3 | B2 |
+| `langchain-core` | 1.9.6 | B2 |
+| `langgraph` | 1.3.6 | B3 |
+| `anthropic` | 2.25.0 | B2 |
+
+## 13. The `committee-session` export
+
+Mapping of a `completed` review (A0014 invariant 8). Consumers: the governance tooling's meeting logging (Epic D) and, indirectly, the verdict line of a dossier checked by G3, written by the owner from the export.
+
+The export is computed only from the persisted `Record` (tables `reviews`, `review_content`, `ledger`), by a deterministic function, so that it can be reproduced from the store until content purge; after purge it answers `410 content_purged`. A field whose source is absent takes the value of the last column; nothing is invented or estimated. Every `completed` review that §5 allows is exportable, including one whose consolidator failed (V02).
+
+| Export field | Persisted source | Transformation | Value when unavailable |
+|---|---|---|---|
+| `session_id` | `review.session_id` | none | always present |
+| `timestamp` | `review.timing.finished_at` | none | always present for `completed` |
+| `question` | `question` | none | export refused after purge (`410`) |
+| `session_type` | `review.type` | none | always present |
+| `issue_ref` | `review.reference.issue` | none | `null` |
+| `experts_used` | `review.experts_used` | none | always present |
+| `expert_versions` | panel version per expert, from `review.versions.panel` | `{expert_id: "<panel id>@<version>"}` | always present |
+| `model` | `models[]` row of node `consolidator`, last attempt | its `returned_model` | `null` when the consolidator received no provider response or did not run; never the requested model |
+| `finops.actual_usd`, `finops.charged_usd` | `review.cost` | none | `actual_usd` `null` when one attempt has unknown usage (§6.4) |
+| `finops.input_tokens`, `output_tokens`, `cache_read_tokens` | `review.cost.usage` | none | `null` when `review.cost.usage` is `null` |
+| `advisory_only`, `human_review_required`, `engine`, `export_version` | constants | `true`, `true`, `areopagus`, `1` | — |
+| `expert_opinions[].expert_id` | `findings[].expert` | one entry per expert of `experts_used`, failed experts included | — |
+| `expert_opinions[].score`, `confidence` | none in the `Record` | — | `null` |
+| `expert_opinions[].key_findings` | `findings[].items[].title` | in finding-id order | `[]` for a failed expert |
+| `expert_opinions[].evidence_refs`, `risks`, `recommendations` | none in the `Record` | — | `[]` |
+| `verdict.status` | `review.verdict` | none | always present |
+| `verdict.code` | `review.versions.verdict_rule` | none | always present |
+| `verdict.reason` | `review.verdict_reason` | none | always present for `completed` |
+| `verdict.consensus_strength` | none in the `Record` | — | `null` |
+| `verdict.areas_of_agreement`, `for`, `against`, `recommendations` | none in the `Record` | — | `[]` |
+| `verdict.areas_of_dissent` | `consolidation.disagreements` | none | `[]` when the consolidator failed or did not run |
+| `verdict.blockers` | `review.blockers[].title` | in blocker-id order | `[]` when there is no blocker |
+
+A field that has no source today gets one only if a later Story adds it to the persisted `Record` and to this table: a change of `api/openapi.yaml`, a sensitive path. The contract test (A0014 invariant 8) validates the export of every `completed` row of §5 against `CommitteeSession`.
+
+Fields that only today's engine produces (retrieval statistics, dual-model markers) are added with explicit empty values once their exact names are confirmed from a sanitised sample (B5); nothing is invented. Adding them is a change of `api/openapi.yaml`, a sensitive path.
+
+## 14. Open items
+
+| Item | Owner | Stop rule |
+|---|---|---|
+| Middleware runs before routing for every `/v1/*` request, unknown paths included | B1 | If not, B1 stops and returns to the committee |
+| The router matches `/v1/reviews/{review_id}:cancel` | B1 (routing test) | If not, the path becomes `/cancel` through an amendment of A0014 |
+| `max_concurrency` bounds a `Send` fan-out | B3 | Otherwise a semaphore in the expert node; if neither, B3 stops |
+| The egress transport can validate and commit the dispatch intent before the first byte | B2 | If not, B2 stops and returns to the committee |
+| Name of the "resumable messages" resume token | B2 | Refused anyway by the allow list; B2 records the name |
+| The request-key allow list matches the pinned SDK | B2 | A missing key is added by a reviewed change, never by widening the check |
+| Input bound per allowed model | B2 | No paid call without it |
+| Names of the engine-specific `committee-session` fields | B5 | Not exported until confirmed |
+| The structural validation of `api/openapi.yaml` and both schemas, the resolution of every internal `$ref`, the synthetic instances and the contract lint of P15 (plan of A3, §7) become permanent checks | B1 (contract tests in CI) | B1 does not close without them; `openapi-spec-validator` alone is not enough, since it does not report an unresolved internal `$ref` (PR review of A3) |
+| Native structured output through the pinned `langchain-anthropic` | B2 | If unavailable, B2 stops (A0016 invariant 1) |
diff --git a/documentation/process/CLAUDE_CODE_SESSIONS.md b/documentation/process/CLAUDE_CODE_SESSIONS.md
index 42ffb66..480ea14 100644
--- a/documentation/process/CLAUDE_CODE_SESSIONS.md
+++ b/documentation/process/CLAUDE_CODE_SESSIONS.md
@@ -103,6 +103,7 @@ Copy each list into the Story when it is created and into its plan dossier as ac
 - [ ] Sentinel test over all listed channels and injection points (§12 row 15).
 - [ ] Step 2 of the A1 test plan repeated with real code (§12, "Not changed").
 - [ ] Also: the `qa` and hook skip is removed (§2 fact 4); versions re-checked before pinning (§2 fact 6).
+- [ ] Contract checks in CI: structural validation of `api/openapi.yaml` and of both schemas, resolution of every internal `$ref` (not reported by `openapi-spec-validator` alone), synthetic instances, the contract lint and the positive and negative controls of the A3 proofs (PR review of A3, session `10ef2359`).

 ### B2

diff --git a/documentation/process/COMMITTEE_CONTEXT.md b/documentation/process/COMMITTEE_CONTEXT.md
index 3c29e23..ef37222 100644
--- a/documentation/process/COMMITTEE_CONTEXT.md
+++ b/documentation/process/COMMITTEE_CONTEXT.md
@@ -1,6 +1,6 @@
 # Areopagus — committee review context

-**Context**: `areopagus` · **Version**: 7 · **Date**: 2026-12-23 · **Source**: framing dossier revision 2, plan of `CVN-N017-EA-S01` revision 6 and plan of `CVN-N017-EA-S02` revision 2
+**Context**: `areopagus` · **Version**: 8 · **Date**: 2026-12-23 · **Source**: framing dossier revision 2, plan of `CVN-N017-EA-S01` revision 6, plan of `CVN-N017-EA-S02` revision 2 and plan of `CVN-N017-EA-S03` revision 3; design document `documentation/design/areopagus.md`

 > **What this file is.** The review context of the Areopagus repository: everything an expert of the committee needs to judge an Areopagus dossier, in one self-contained file. It is given to the committee with each dossier, ahead of it, and it depends on no file of another repository. It is public by construction, like the dossiers (A0012 invariant 4). It is not a context of the service's private bundle (A0005): it describes this repository to its reviewers, and holds no prompt, panel or private reference material.
 >
@@ -52,7 +52,7 @@ The service spends money on every call and holds a paid model API key. Its repos

 | Epic | Content |
 |---|---|
-| A — Foundation | A1 bootstrap; A2 GitHub settings, CodeRabbit, governance wiring; A3 design document, `api/openapi.yaml`, bundle schema |
+| A — Foundation | A1 bootstrap; A2 GitHub settings, CodeRabbit, governance wiring; A3 design document (`documentation/design/areopagus.md`), `api/openapi.yaml`, bundle schema and approved model catalogue schema (`api/schemas/`) |
 | B — Engine and API v1 | B1 skeleton (config, observability gates, auth, HTTP, pins); B2 model client and fake model server; B3 store, queue, LangGraph graph, budgets; B4 pre-flight scan and injection controls; B5 estimates, cancel, list, export |
 | C — Cluster deployment | C1 Dockerfile, Helm chart, NetworkPolicy, runbook; C2 feasibility with a synthetic bundle; C3 real bundle and parity run against today's committee |
 | D — Migration | The governance tooling calls Areopagus; the calling projects' documents updated |
@@ -99,16 +99,16 @@ Status: drafts in the plan of Story A1, active when its PR merges. ADR files are
 | A0002 | Only outbound dependency: the model provider's API, through `langchain-anthropic` on the official `anthropic` SDK | Only `src/areopagus/model/` imports `langchain_anthropic` or `anthropic`. No other LangChain model integration and no `init_chat_model` with a provider chosen at run time. No request field is fetched. The key is read from its file and passed in code, never through an environment variable that LangChain reads implicitly. Provider facts are cited from both the provider's and LangChain's documentation. No MCP endpoint here |
 | A0003 | Dedicated, isolated namespace on the owner's cluster | Default-deny; egress only to DNS, the collector and the model API, by published ranges, an FQDN policy or an egress proxy, never "443 anywhere" alone. Hardened pods; Secrets as files; generic chart; no image-push workflow; only `/v1/*` routed; FastAPI's `/openapi.json`, `/docs` and `/redoc` disabled; `Recreate` rollout (one writer). DNS as a covert channel accepted and recorded |
 | A0004 | Mandatory caller authentication | Keys `areo_<client>_<secret>`, client id without underscore, SHA-256 stored; strength guaranteed by the private generator (≥ 256 bits); format checked at request, hash format at load. Scopes, daily budget and rate limits per client. Start-up refused without valid clients. Authentication in a global middleware before routing, returning `problem+json`; never per-route `Depends`. No path issues keys. Client file reloaded without restart. No API gateway |
-| A0005 | Panels, prompts and contexts are private | Bundle from a private repository, mounted read-only; refused if a model is not allowed or has no price. The API never returns prompt or context text; outputs are scanned for prompt canaries and verbatim spans before being returned. Bundle version in every result |
+| A0005 | Panels, prompts and contexts are private | Bundle from a private repository, mounted read-only; refused if a model is not in the approved model catalogue. The API never returns prompt or context text; outputs are scanned for prompt canaries and verbatim spans before being returned. Bundle version in every result |
 | A0006 | Minimal, exact-pinned dependencies | `==` everywhere; hash-locked `uv.lock`; `uv sync --locked`; public PyPI only, except the root project's own `editable`/`virtual = "."` lock entry. Allowed runtime and development dependencies listed only in `policy.toml`; changing them needs an ADR (G4). `langsmith` importable only by `tracing_policy.py`. Actions pinned by SHA |
 | A0007 | No silent fallback | Configuration and bundle validated at start-up. Strict request schemas; `problem+json` errors. Invalid model output fails, never repaired. SDK `max_retries=0`; no `with_retry`, `with_fallbacks`, `RetryPolicy` or provider-side model switch (AST check); a declared retry or fallback is its own gated node. A review interrupted while running or queued fails, never resumed |
-| A0008 | Structured logging, no content in telemetry | One `log_event` helper; a content-dropping handler on the root logger (name, level, exception type only). Spans through one helper with `record_exception=False` and `set_status_on_exception=False`. Warnings and exception hooks routed. Never in a field: keys, artifact, title, question, prompts, findings, consolidation. Sentinel test over every caller field and fake provider bodies, checked in exporter, stdout, stderr, responses and failure records |
+| A0008 | Structured logging, no content in telemetry | Terminal events `review_completed`, `review_failed`, `review_cancelled` (added by A3), `review_refused`. One `log_event` helper; a content-dropping handler on the root logger (name, level, exception type only). Spans through one helper with `record_exception=False` and `set_status_on_exception=False`. Warnings and exception hooks routed. Never in a field: keys, artifact, title, question, prompts, findings, consolidation. Sentinel test over every caller field and fake provider bodies, checked in exporter, stdout, stderr, responses and failure records |
 | A0009 | Public repository hygiene | No secret, host, cluster, registry or personal identifier. Secret scan and forbidden-strings hook. `example.invalid`. Synthetic fixtures |
 | A0010 | Story-driven process with gated reviews | PR-only `main`. Conventional titles with a Story id. G3 paths. One Story in progress |
 | A0011 | OpenProject orchestrates; identifiers only | The running service never contacts OpenProject; `reference` fields are opaque labels |
 | A0012 | Committee reviews apply to Areopagus too | Verdict block in every plan. `REJECTED` and `INCONCLUSIVE` block the next step unless re-run or waived. Evidence block bound to the reviewed commit (G5); session existence checked by the owner until Epic D. Dossiers public. Areopagus never reviews a change to its own verdict rule, graph or bundle schema with that same change |
 | A0013 | Fail-closed observability | Start-up refused without OTLP export. States from the service's own exports: `UNAVAILABLE` at start-up until the collector accepts `server_started`, `HEALTHY`, `DEGRADED` within the grace period, `UNAVAILABLE` beyond it; in `UNAVAILABLE` no new review and no new model call, authenticated reads stay available. End-to-end proof (Loki, Grafana) checked outside the service: deployment check and a heartbeat alert to the owner |
-| A0014 | Asynchronous reviews, deterministic verdict, capped spend | SQLite is the admission queue. `status` separate from `verdict`. Finding ids assigned by code. Consolidator failure (schema or screen) versus mapping defect. `REJECTED` if any expert `manipulation_attempt`, a consolidated blocker, an established blocker not validly dismissed whatever its consolidated severity, or a mapping defect involving one; if the consolidator fails, expert blockers still give `REJECTED`. `INCONCLUSIVE` if quorum not reached, a mandatory expert failed, insufficient evidence, a valid dismissal or another mapping defect. Normative decision table; property and monotonicity tests. Per-call reservation over the full rendered request; the input bound per model is a B2 exit criterion. Cancellation with scope `reviews:cancel` |
+| A0014 | Asynchronous reviews, deterministic verdict, capped spend | SQLite is the admission queue. `status` separate from `verdict`. Finding ids assigned by code. Consolidator failure (schema or screen) versus mapping defect. `REJECTED` if any expert `manipulation_attempt`, a consolidated blocker, an established blocker not validly dismissed whatever its consolidated severity, or a mapping defect involving one; if the consolidator fails, expert blockers still give `REJECTED`. `INCONCLUSIVE` if quorum not reached, a mandatory expert failed, insufficient evidence, a valid dismissal or another mapping defect. Normative decision table; property and monotonicity tests. Per-call reservation over the full rendered request, at the prices of the **approved model catalogue** (server configuration, not the bundle; amended by A3); no paid call without a verified input bound (B2 exit criterion). A caller's expert selection narrows the experts that run, never the panel's quorum or mandatory experts. Four caps: request, panel, client daily, service daily. Cancellation with scope `reviews:cancel` |
 | A0015 | Artifacts are untrusted | Every caller field scanned, raw and normalised, before any model call; only a category returned (refusal stays observable; rate limits). Per-request random delimiters. `manipulation_attempt` gives `REJECTED` in code. Expert outputs screened before the consolidator and framed as data; a rejected expert output fails that expert only. Start-up refused without the forbidden-strings list |
 | A0016 | The engine is a LangGraph graph over LangChain chat models | `gate → expert × N (Send) → screen → gate → consolidate → screen → verdict → record`. Nodes are this repository's code. No prebuilt agent, `ToolNode`, `bind_tools` or third-party subgraph. Native structured output (B2 stops if unavailable). No node raises; `record` is terminal, its failure stops admissions. Only `tracing_policy.py` imports `langsmith`; start-up refused on `LANGSMITH_*`, `LANGCHAIN_*`, `LANGGRAPH_*`, `ANTHROPIC_*`; `trust_env=False` |
 | A0017 | The review store | SQLite, one writer, WAL, `busy_timeout`, `BEGIN IMMEDIATE`. Admission queue with atomic claim. Spend ledger per attempt: `RESERVED`, `DISPATCH_INTENT` (committed before any send), `SETTLED`, `RELEASED` (only if certainly not sent), `UNKNOWN` (held until reconciled). Retention by category (content and blocker titles 90 days). Encrypted online backup to a second volume; after a restore, purge first and no budget given back. Full volume, record failure or corruption: stop admitting, never recreate |
@@ -150,7 +150,7 @@ Each condition has a contract test:

 ### Money and verdict integrity (A0014, A0015)

-- Worst-case reservation per call against the four caps, atomic, recorded in the spend ledger; the dispatch intent committed before the send; unknown usage kept as spent; a restore never gives back budget. A cap is absolute only for models whose input bound B2 has established.
+- Worst-case reservation per call against the four caps, atomic, recorded in the spend ledger; the dispatch intent committed before the send; unknown usage kept as spent; a restore never gives back budget. No paid call runs for a model without the input bound established by B2. Prices and bounds come only from the approved model catalogue, never from the bundle. The egress transport checks the final provider request against an allow list and sends at most one request per attempt, after an atomic `RESERVED → DISPATCH_INTENT`; a response from another model fails the attempt, charges the higher of reserved and actual cost, and stops new model calls until the owner reconciles (design §6–§7).
 - The verdict rule reads expert findings: an expert blocker or `manipulation_attempt` never yields `PASSED`, whatever the consolidator does; property-based test.
 - `budget_usd` can lower, never raise, a cap.
 - Pre-flight scan before any model call. Size limits before the scan. Matching text never logged or returned.
@@ -188,8 +188,8 @@ Areopagus is internet-facing, spends money on every accepted request, holds a pa

 | Threat | Controls |
 |---|---|
-| Anyone on the internet submits reviews and spends the owner's money | Mandatory authentication (A0004); per-request, per-panel and per-client daily caps (A0014); rate limits; a spend limit on a dedicated provider workspace |
-| A compromised caller key | Scopes; per-client daily cap; revocation by Secret update and rollout; `auth_refused` and spend on the dashboard |
+| Anyone on the internet submits reviews and spends the owner's money | Mandatory authentication (A0004); the four caps of A0014: per request, per panel, per client per day and for the service per day; rate limits; a spend limit on a dedicated provider workspace |
+| A compromised caller key | Scopes; per-client daily cap; revocation by a Secret update, applied by the client-file reload without restart or rollout (A0004 invariant 5); `auth_refused` and spend on the dashboard |
 | The service is used to reach the internet or the cluster (SSRF, pivot) | No URL input (A0002); egress limited to the model API at two layers (A0003) |
 | The model API key leaks | Secret mounted as a file, read in code; never in an environment variable read implicitly by a library; never in logs; dedicated provider workspace; rotation runbook |
 | A secret or private address in a dossier is sent to the provider | Pre-flight scan and forbidden-strings list before any model call (A0015) |
@@ -207,7 +207,7 @@ Areopagus is internet-facing, spends money on every accepted request, holds a pa

 - **H11**: LangGraph and the LangChain packages contact no host other than the model API when LangSmith tracing is off. B2 proves it with the egress contract test, and C2 with the cluster isolation test.
 - **H3**: volume of tens of reviews a week; one replica and SQLite suffice.
-- **H4**: default quorum "all experts": with one failed expert, the quorum is not reached and the verdict is at best `INCONCLUSIVE`. No successful expert, or a failed consolidator: the review is `failed`.
+- **H4**: default quorum "all experts": with one failed expert, the quorum is not reached and the verdict is at best `INCONCLUSIVE`. No successful expert: the review is `failed`. A failed consolidator: `REJECTED` if an established expert blocker or a `manipulation_attempt` exists, otherwise `failed` (A0014).

 ## 5. Instruction to the reviewer

diff --git a/observability/README.md b/observability/README.md
index f5a9c98..9564a1a 100644
--- a/observability/README.md
+++ b/observability/README.md
@@ -20,8 +20,24 @@ Chain: OpenTelemetry (Python API and SDK, OTLP exporter) → collector → Loki
 | `review_failed` | Terminal: no verdict | `code` (e.g. `interrupted`, `output_rejected`, `store_unavailable`), spent cost | A0008 inv. 3 |
 | `budget_exceeded` | A gate refuses a reservation | `review_id`, cap reached | framing §8, A0014 inv. 3 |
 | `export_failed` | An OTLP export failed (also logged on stdout) | `code`, observability state | framing §8, A0013 inv. 2 |
-
-Every review emits `review_requested` and exactly one terminal event (`review_completed`, `review_failed` or `review_refused`) with `review_id`, `client_id`, `duration_ms`, `outcome` and, on failure, `code` (A0008 invariant 3). Events that the ADRs require without fixing a name (client-file reload refused, A0004 inv. 5; store stop, A0017 inv. 7; retention purge counts, A0017 inv. 5; cancellation, A0014) are named in the design document (A3) and added here.
+| `review_cancel_requested` | A cancel is accepted for a running review | `review_id`, `client_id` | A0014; design §4.2 |
+| `review_cancelled` | Terminal: the review reached `cancelled` | `review_id`, `client_id`, `duration_ms`, `cost_usd`, `outcome`, `event_id` | A0008 inv. 3 (amended by A3) |
+| `review_degraded` | Quorum reached with a non-mandatory expert failed | `review_id`, failed count | A0014; design §5 |
+| `idempotency_replayed`, `idempotency_conflict` | A replay of an admitted request; a key reused with another body | `client_id`, `review_id` | A0017 inv. 4; design §3.3 |
+| `rate_limited` | A client rate limit refused a request | `client_id` | A0004; design §2.3 |
+| `client_file_reloaded`, `client_file_refused` | A client file is applied or refused | `outcome`, client count, `code` | A0004 inv. 5 |
+| `catalogue_reloaded`, `catalogue_rejected`, `bundle_rejected` | The model catalogue or the bundle is applied or refused | `code`, failed rule | A0005 inv. 2, A0014 inv. 3; design §8 |
+| `reservation_created`, `reservation_settled`, `reservation_released`, `reservation_unknown`, `reservation_reconciled` | Each spend-ledger transition | `review_id`, `attempt_id`, `expert`, `model`, `cost_usd`, `code` | A0014 inv. 3, A0017 inv. 2 |
+| `request_rejected` | The egress transport refuses a model request before sending | `expert`, `model`, rule | A0007 inv. 4; design §7.3 |
+| `model_mismatch`, `cap_overrun`, `spend_reconciliation_required` | The provider answered with another model or extra usage; charge above a cap; spend state set | `expert`, `model`, `cost_usd` | A0007 inv. 4, A0014 inv. 3; design §6.5, §7.4 |
+| `ledger_recovered` | Start-up recovery of the spend ledger | counts per transition | A0017 inv. 2 |
+| `store_unavailable` | Admissions stop (full volume, `record` failure, integrity check) | `code` | A0017 inv. 7 |
+| `retention_purged` | A purge run ends | counts per class | A0017 inv. 5 |
+| `backup_completed`, `backup_failed` | The daily backup ends | `duration_ms`, `code` | A0017 inv. 6 |
+
+Every review emits `review_requested` and exactly one terminal event (`review_completed`, `review_failed`, `review_cancelled` or `review_refused`) with `review_id`, `client_id`, `duration_ms`, `outcome` and, on failure, `code` (A0008 invariant 3). Terminal events of a stored review go through the outbox and carry a stable `event_id`: delivery is at least once, and consumers count distinct `event_id` (design §4.3). The events that the ADRs require without fixing a name are named in `documentation/design/areopagus.md` §9 and listed above.
+
+Labels stay low-cardinality: the collector promotes only `service_name` and `event` to Loki labels; `review_id`, `client_id` and the other fields stay in the record body.

 ## Golden fields

````

## 7. Question for the committee

1. Do §3a and P16 close B1 of `10ef2359`? In particular, is every `completed` row of the decision table now representable and exportable, with `null` and `[]` and nothing invented?
2. Do the formula of design §6.3, the B3 property and P17 close B2?
3. Do the M1–M5 corrections and the B1 obligation answer the corrections of `10ef2359`? Is `verdict_reason` an acceptable source for `verdict.reason`?
4. Do the revision 2 corrections leave the points that `10ef2359` validated unchanged and without regression? Those points are:
   - conformance to the plan and O1–O4;
   - the A0008 and A0014 amendments;
   - `COMMITTEE_CONTEXT.md` v8;
   - P15 covering P2 for A3.

---

## Verdict

**Verdict**: `PASSED` · **Date**: 2026-12-23 · **Committee session**: `d380bc59` · **Meeting**: not recorded

**Blockers**: None. B1 and B2 of session `10ef2359` are closed:
- the nullable provider response and usage fields support the reviewed A0014 failure scenarios;
- the reservation formula includes every applicable input price category, `cache_read` included.

M1–M5 are accepted. The permanent contract validation obligation is carried into B1. `verdict_reason` is accepted: a deterministic reason from the verdict rule is preferable to free text from the consolidator. The verdict applies to the reviewed content tree `0b2447140f5c06b45b64696d10612df1efd42e3f`. The owner verifies before merge:
- that the final tree matches;
- the evidence binding;
- the CI checks on the final head.

Sessions: `10ef2359` (revision 1, `REJECTED`), `d380bc59` (revision 2, `PASSED`), both manual.

**Owner decision**: pending.

**Waiver**: None.
