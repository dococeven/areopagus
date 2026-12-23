# PR review — `CVN-N017-EA-S03` — PR #11 — revision 3, differential

**Story**: `CVN-N017-EA-S03` · **PR**: #11 · **Plan**: `documentation/reviews/2026-12-23-CVN-N017-EA-S03-design-api-contract-plan.md` (revision 3, `PASSED`, session `e1075af4`) · **Date**: 2026-12-23
**Reviewed base**: `dfdc4d75eee151dfd0b2309904d3ba04e77aeaff` (the PR's base) · **Previously reviewed**: commit `608a9189e40a9ff5239f0bb6974ba4dee19b3f9a`, tree `0b2447140f5c06b45b64696d10612df1efd42e3f`, session `d380bc59`, `PASSED` · **Reviewed content head**: `4ca4fcccdd288aa1386bf8fb093e131910c6a325`, tree `7735374f3dce37491f82fd04e5c6772a282e1a3c` · **Revision**: 3. The next commit adds this dossier, with no other change, and is the reviewed head of the evidence block.

> Self-contained and public (A0012 invariant 4). This review is **differential**: it covers only the changes from `608a918` to `4ca4fcc`, made by three CodeRabbit rounds and one owner decision. Everything up to `608a918` was reviewed in sessions `10ef2359` (`REJECTED`) and `d380bc59` (`PASSED`), with the full diff in `documentation/reviews/2026-12-23-CVN-N017-EA-S03-pr-review.md`. That earlier review stands as long as the changes below leave its content and assumptions intact; §4 checks this. The text above `## Verdict` is digested into the `committee_review` evidence block (`dossier_sha256`). Any later change other than the verdict block needs a new review.

## 1. What changed since `608a918`

Commits: `8f4031b` (CodeRabbit round 1), `44ef183` (A0001 amendment and CodeRabbit round 2), `4ca4fcc` (CodeRabbit round 3). There are 9 files: 52 lines added and 27 removed. No code, no dependency, no workflow, no script.

- **Cancellation race** (design §4.2). Before, a `queued` cancel used `WHERE status IN ('queued', 'running')`. If the worker claimed the review in between, the cancel could write `cancelled` without setting `cancel_requested`, and the gate would then start paid calls. Now:
  - the cancel is `WHERE status = 'queued'`, and the worker's claim is also conditional on `queued`;
  - if the cancel changes no row, the handler follows the running path (`cancel_requested = 1 WHERE status = 'running'`, `202`), or returns the final review;
  - every gate reservation requires `status = 'running' AND cancel_requested = 0`;
  - the final update of a running review is `WHERE status = 'running'`, and its terminal event carries every attempt's cost.
- **Open reservations** (design §6.4). `charged_usd` equals `reserved_usd` from creation until settlement, so open rows count in full against the caps. It is `0` once `RELEASED`.
- **Effort** (design §7.1, §7.3). `ChatAnthropic` receives `effort`. In `langchain-anthropic` 1.9.3, `reasoning_effort` (alias `effort`) configures `output_config.effort`; verified in the package source on 2026-12-23. Without it the node's effort was silently ignored. The level-2 binding carries the effort, and the transport checks that `output_config.effort` equals it.
- **Level 3, usage bounds** (design §7.4). The response's usage is checked against the reserved bounds:
  - `input_tokens + cache_read_input_tokens + cache_creation_input_tokens ≤ input_tokens_bound`;
  - `output_tokens ≤ max_tokens`.

  A usage beyond a bound fails the expert with `usage_overrun`, a new value in `ExpertFailureCode`, `AttemptOutcome` and the events. It follows the level-3 path: charge at the higher of the reservation and the actual cost, `cap_overrun`, `RECONCILIATION_REQUIRED`. The B2 tests cover one case per bound. This closes the gap where the B3 property `reserved ≥ actual` assumed bounds that nothing enforced.
- **Catalogue reload** (design §8.3). A reload is refused if the active bundle would break a loader invariant against it: a referenced model removed, `max_tokens` above the new `max_output_tokens`, an unsupported effort, a fallback pair no longer permitted, or an input bound removed with the real provider. `enabled: false` stays accepted. A reload therefore never leaves a bundle that the next start-up would refuse.
- **Money range** (contract, design §6.1). `MoneyAmount` has no upper bound on its integer part (`maxLength: 40`), so a charge above every cap after a divergence stays representable. `PositiveMoneyAmount` (prices, caps, `budget_usd`) keeps six integer digits.
- **Estimates** (contract, design §3.4):
  - `Estimate.input_bounds` (required) returns `node`, `model` and `input_tokens_bound` for every node, as plan §3.3.12 asked;
  - estimates skip the `Idempotency-Key` step, as the contract already did.
- **Reserved node id.** The bundle schema refuses `consolidator` as an expert id, so a node id names one node (design §8.4).
- **Smaller alignments**:
  - `verified_on` has a date `pattern`;
  - the bundle description requires presence only at load, and the gate refuses a disabled model;
  - the `cap_overrun` row of `observability/README.md` names the reservation trigger.
- **A0001 invariant 2, amended by owner decision on 2026-12-23.** Superseding applies to `active` ADRs. A `draft` ADR may be amended in place; its History line names the Story and the decision, and the index records it.
  - All ADRs are still `draft`, so the A0008 and A0014 amendments of this PR conform.
  - The index, `COMMITTEE_CONTEXT.md` (A0001 row) and the `documentation/adr/**` instruction in `.coderabbit.yaml` are aligned.

## 2. Sensitive paths touched since `608a918`

- `api/openapi.yaml`, `api/schemas/bundle.schema.json`, `api/schemas/model-catalogue.schema.json`: the contract and the schemas.
- `documentation/process/COMMITTEE_CONTEXT.md`: the A0001 row.
- `.coderabbit.yaml`: the hand-written `documentation/adr/**` instruction, after the `policy-render` END marker. `make policy-render` and the `policy-render` hygiene check pass.

No control is weakened. Four controls are made stricter:
- the cancellation predicates;
- usage enforcement at level 3;
- reload refusal;
- the reserved id.

The only relaxation is A0001's draft exception, an owner decision in the same PR.

## 3. CodeRabbit comments and their treatment

| # | Round | Comment | Treatment |
|---|---|---|---|
| 1 | 1 | `MoneyAmount` cannot hold a charge above the caps | Fixed: unbounded integer part |
| 2 | 1 | `Estimate` lacks the input bound used | Fixed: `input_bounds` |
| 3 | 1 | Export fields without a source in `Record` | Already fixed in `608a918` (design §13) |
| 4 | 1 | Bundle description says "enabled" at load | Fixed: presence only; the gate refuses disabled models |
| 5 | 1 | `verified_on` format not asserted | Fixed: `pattern` |
| 6 | 1 | A0008 and A0014 amended in place, not superseded | Escalated; owner decision: A0001 amended (draft exception) |
| 7 | 1 | Estimate step 7 (`Idempotency-Key`) contradicts the contract | Fixed |
| 8 | 1 | A queued cancel can cancel a claimed review | Fixed: conditional predicates, gate check |
| 9 | 1 | `charged_usd` undefined for open reservations | Fixed |
| 10 | 1 | `effort` not passed to `ChatAnthropic` | Fixed, verified in the pinned package |
| 11 | 1 | Catalogue reload can break the active bundle | Fixed: reload refused |
| 12 | 1 | V02 export values undefined | Already fixed in `608a918` |
| 13 | 1 (on `3915963`) | Level 3 does not check usage against the bounds | Fixed: `usage_overrun`. The plan dossier is not edited, because its verdict covers its text; the design carries the rule |
| 14 | 2 | G5 evidence stale | Expected; this review renews it |
| 15 | 2 | `consolidator` usable as an expert id | Fixed: reserved |
| 16 | 2 | `cap_overrun` row names the wrong trigger | Fixed |
| 17 | 3 | `.coderabbit.yaml` ADR instruction contradicts amended A0001 | Fixed |

CodeRabbit's review of `4ca4fcc` raised no comment.

## 4. Tests, evidence and non-regression

- **Validators on `4ca4fcc`**:
  - `openapi-spec-validator` 0.9.0: `api/openapi.yaml: OK`.
  - `check-jsonschema` 0.40.0 `--check-metaschema` on both schemas: `ok -- validation done`.
- **Local checks**: `pre-commit run --all-files`, the hygiene checks, the forbidden-strings check and the 114 script tests pass.
- **CI on `4ca4fcc`**: `qa` and `repo-hygiene` pass. `guardrails` fails on G5 only, because changes were made after the reviewed commit; this review addresses it.
- **Proofs**: the same uncommitted script was run again with jsonschema 4.26.0 and pyyaml 6.0.5. Every control of revisions 1 and 2 (P1–P20) gives the same result as before, which is the non-regression check. P2 is still the known validator gap, covered by P15. The new controls:

| # | Check | Expected | Result |
|---|---|---|---|
| P21a | `MoneyAmount` `"1000000.999998"` | PASS | PASS |
| P21b | `MoneyAmount` of 41 characters | FAIL | FAIL |
| P21c | `PositiveMoneyAmount` `"1000000"` | FAIL | FAIL |
| P21d | `Estimate` with `input_bounds` | PASS | PASS |
| P21e | `Estimate` without `input_bounds` | FAIL | FAIL |
| P21f | Catalogue `verified_on` `"unknown"`, `"2026-13-01"`, `"2026-12-32"` | FAIL | FAIL ×3 |
| P21g | `ModelCall` with outcome `usage_overrun` | PASS | PASS |
| P21h | `FailedExpert` with code `usage_overrun` | PASS | PASS |
| P22a | Bundle with an expert named `consolidator` | FAIL | FAIL |
| P22b | Synthetic bundle, unchanged | PASS | PASS |

  In total, 102 of 103 cases give the expected result; the one difference is P2.
- **Non-regression of what `d380bc59` accepted**:
  - the B1 fields (nullable model and usage), the B2 formula, M1–M5, `verdict_reason` and the purge constraints are unchanged, as the diff shows;
  - the P16–P20 results are unchanged;
  - `MoneyAmount` is widened only upwards, and the O4 zero table (P15c) keeps its results;
  - the decision table and the export mapping are untouched.

No test calls the real model API or needs a real key.

## 5. Departures

- **A0001 amendment.** It is not in the plan: it is an owner decision of 2026-12-23, recorded in A0001's History line and in the index.
- **`usage_overrun`, the reload refusal and the cancellation predicates** go beyond the plan's text without contradicting it. They make the plan's own invariants enforceable: `reserved ≥ actual` (§3.3.8), "a cancel never starts a model call" (§3.3.6), and the catalogue as authority (§3.3.7).
- **The plan dossier** is unchanged.

## 6. The diff

`git diff -U1 608a918 4ca4fcc -- . ':!documentation/reviews'`. The repository's `trailing-whitespace` hook removes the single space of blank context lines; apart from that, the text below is that command's output byte for byte:

````diff
diff --git a/.coderabbit.yaml b/.coderabbit.yaml
index e0422e9..9c12ca7 100644
--- a/.coderabbit.yaml
+++ b/.coderabbit.yaml
@@ -83,4 +83,6 @@ reviews:
         ADR comes with documentation/adr/index.md and
-        documentation/process/COMMITTEE_CONTEXT.md (G4), and that a decision is
-        superseded by a new ADR rather than rewritten.
+        documentation/process/COMMITTEE_CONTEXT.md (G4), and that a changed
+        decision of an `active` ADR is superseded by a new ADR rather than
+        rewritten; a `draft` ADR may be amended in place when its History line
+        names the Story and the decision (A0001 invariant 2).
     - path: "src/areopagus/engine/**"
diff --git a/api/openapi.yaml b/api/openapi.yaml
index b558844..94938e5 100644
--- a/api/openapi.yaml
+++ b/api/openapi.yaml
@@ -560,5 +560,6 @@ components:
     MoneyAmount:
-      description: Decimal string in USD, zero or positive, at most six decimals.
+      description: Decimal string in USD, zero or positive, at most six decimals. No upper bound on the integer part, so that a charge above every cap after a level-3 divergence stays representable (design section 6.1).
       type: string
-      pattern: '^(0|[1-9][0-9]{0,5})(\.[0-9]{1,6})?$'
+      maxLength: 40
+      pattern: '^(0|[1-9][0-9]*)(\.[0-9]{1,6})?$'
     PositiveMoneyAmount:
@@ -618,2 +619,3 @@ components:
         - model_mismatch
+        - usage_overrun
         - model_not_allowed
@@ -622,3 +624,3 @@ components:
       type: string
-      enum: [settled, released, unknown, request_rejected, model_mismatch]
+      enum: [settled, released, unknown, request_rejected, model_mismatch, usage_overrun]
     CancellationReason:
@@ -745,3 +747,3 @@ components:
       additionalProperties: false
-      required: [low_usd, high_usd, catalogue_version, price_version, panel, context, experts]
+      required: [low_usd, high_usd, catalogue_version, price_version, panel, context, experts, input_bounds]
       properties:
@@ -758,2 +760,16 @@ components:
           items: { $ref: '#/components/schemas/Id' }
+        input_bounds:
+          description: The input bound used for each node and model of the estimate, declared fallbacks included (design section 3.4).
+          type: array
+          items:
+            type: object
+            additionalProperties: false
+            required: [node, model, input_tokens_bound]
+            properties:
+              node:
+                description: The expert id, or `consolidator`.
+                type: string
+                pattern: '^[a-z0-9][a-z0-9-]{0,31}$'
+              model: { type: string }
+              input_tokens_bound: { type: integer, minimum: 1 }
     Links:
diff --git a/api/schemas/bundle.schema.json b/api/schemas/bundle.schema.json
index a2fdc83..ab6743f 100644
--- a/api/schemas/bundle.schema.json
+++ b/api/schemas/bundle.schema.json
@@ -4,3 +4,3 @@
   "title": "Areopagus bundle manifest",
-  "description": "The manifest (bundle.yaml, read as JSON data) of the private bundle of panels, prompts and contexts (A0005). It holds composition only: no price, no input bound, no model limit (those live in the approved model catalogue) and no canary (each prompt file carries its own). Rules that JSON Schema cannot express (unique ids, models present and enabled in the catalogue, max_tokens within the catalogue limit, supported effort, permitted fallback, quorum within the number of experts, panel cap within the server maximum, confined file paths, one canary per prompt file) are checked by the loader; see documentation/design/areopagus.md.",
+  "description": "The manifest (bundle.yaml, read as JSON data) of the private bundle of panels, prompts and contexts (A0005). It holds composition only: no price, no input bound, no model limit (those live in the approved model catalogue) and no canary (each prompt file carries its own). Rules that JSON Schema cannot express (unique ids, models present in the catalogue (a disabled model is refused by the gate at reservation, not at load), max_tokens within the catalogue limit, supported effort, permitted fallback, quorum within the number of experts, panel cap within the server maximum, confined file paths, one canary per prompt file) are checked by the loader; see documentation/design/areopagus.md.",
   "type": "object",
@@ -79,3 +79,6 @@
       "properties": {
-        "id": { "$ref": "#/$defs/Id" },
+        "id": {
+          "description": "`consolidator` is reserved for the consolidator node (model calls, estimates, events) and cannot name an expert.",
+          "allOf": [{ "$ref": "#/$defs/Id" }, { "not": { "const": "consolidator" } }]
+        },
         "role": { "type": "string", "minLength": 1, "maxLength": 200 },
diff --git a/api/schemas/model-catalogue.schema.json b/api/schemas/model-catalogue.schema.json
index 68e78b2..85ef71b 100644
--- a/api/schemas/model-catalogue.schema.json
+++ b/api/schemas/model-catalogue.schema.json
@@ -75,3 +75,3 @@
         "source": { "type": "string", "minLength": 1, "maxLength": 300 },
-        "verified_on": { "type": "string", "format": "date" }
+        "verified_on": { "type": "string", "format": "date", "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$" }
       }
diff --git a/documentation/adr/A0001-adrs-file-numbered-written-english.md b/documentation/adr/A0001-adrs-file-numbered-written-english.md
index f4a0ada..0e92dc6 100644
--- a/documentation/adr/A0001-adrs-file-numbered-written-english.md
+++ b/documentation/adr/A0001-adrs-file-numbered-written-english.md
@@ -6,3 +6,3 @@
 **Supersedes**: none · **Superseded by**: none
-**History**: New.
+**History**: New. Invariant 2 amended by `CVN-N017-EA-S03`: superseding applies to `active` ADRs; a `draft` ADR is amended in place with a History note (owner decision, 2026-12-23).

@@ -19,3 +19,3 @@ One Markdown file per decision in `documentation/adr/`, named `A<NNNN>-<kebab-sl
 1. Each ADR has an `Invariants` section. Each item is either a code or configuration invariant, checkable by reading the repository, or a process invariant marked *(process)*, which names its proof artefact: a CI check, a PR record (including the owner's review recorded on the PR), a runbook record or a dossier.
-2. Numbers are never reused or renumbered; a changed decision is a new ADR that supersedes the old one *(process: owner review; deletions and renames are visible to `adr_index`)*.
+2. Numbers are never reused or renumbered. A changed decision of an `active` ADR is a new ADR that supersedes the old one. A `draft` ADR may be amended in place: its History line names the Story and the decision that amended it, and the index records the amendment *(process: owner review; deletions and renames are visible to `adr_index`)*.
 3. The index lists exactly the ADR files (CI: `adr_index`), and a PR that changes an ADR also changes the index and `COMMITTEE_CONTEXT.md` (CI: G4).
diff --git a/documentation/adr/index.md b/documentation/adr/index.md
index 3d04f76..973d9dc 100644
--- a/documentation/adr/index.md
+++ b/documentation/adr/index.md
@@ -2,3 +2,3 @@

-One file per decision (A0001). Status `draft` until the PR of Story `CVN-N017-EA-S01` merges, then `active`. A0009 invariant 1 was amended in wording by `CVN-N017-EA-S02` (example environment file renamed `env.example`). A0008 invariant 3 (`review_cancelled` terminal event) and A0014 invariant 3 (prices and input bounds from the approved model catalogue; no paid call without a verified input bound) were amended by `CVN-N017-EA-S03`.
+One file per decision (A0001). Status `draft` until the PR of Story `CVN-N017-EA-S01` merges, then `active`. A0009 invariant 1 was amended in wording by `CVN-N017-EA-S02` (example environment file renamed `env.example`). A0008 invariant 3 (`review_cancelled` terminal event) and A0014 invariant 3 (prices and input bounds from the approved model catalogue; no paid call without a verified input bound) were amended by `CVN-N017-EA-S03`. A0001 invariant 2 was amended by `CVN-N017-EA-S03`: superseding applies to `active` ADRs; a `draft` ADR is amended in place with a History note.
 CI checks that this list equals the set of `A*.md` files (`adr_index`); a PR that changes an ADR also changes this index and `documentation/process/COMMITTEE_CONTEXT.md` (G4).
diff --git a/documentation/design/areopagus.md b/documentation/design/areopagus.md
index ce63137..721b68a 100644
--- a/documentation/design/areopagus.md
+++ b/documentation/design/areopagus.md
@@ -126,3 +126,3 @@ Acceptance (B5): a replay after the panel was removed from the bundle and the ca

-`POST /v1/estimates` takes the review body, applies steps 1–8 and 10, and computes `low_usd` (every expert and the consolidator at the input bound only, no output) and `high_usd` (the worst case the gates would reserve: input bound plus `max_tokens` at the highest applicable price, for every node including declared fallbacks). No review, no reservation, no scan, no model call, no provider token counting (plan D4).
+`POST /v1/estimates` takes the review body, applies steps 1–6, 8 and 10 (no `Idempotency-Key`: an estimate creates nothing), and computes `low_usd` (every expert and the consolidator at the input bound only, no output) and `high_usd` (the worst case the gates would reserve: input bound plus `max_tokens` at the highest applicable price, for every node including declared fallbacks). The response returns, for each node and model, the `input_tokens_bound` used (`Estimate.input_bounds`). No review, no reservation, no scan, no model call, no provider token counting (plan D4).

@@ -154,3 +154,5 @@ The same constraints apply to `Review` and `ReviewSummary`, which both carry `ca

-- The final status is written by one conditional update (`… WHERE status IN ('queued', 'running')`). The first committed final status wins, cancel or completion; only the winner writes the terminal event to the outbox.
+- A cancel of a `queued` review is one conditional update `… SET status = 'cancelled' WHERE review_id = ? AND status = 'queued'`. If it changes no row, the worker claimed the review meanwhile (its claim is `… SET status = 'running' WHERE status = 'queued'`): the handler follows the `running` path, `… SET cancel_requested = 1 WHERE review_id = ? AND status = 'running'`, and answers `202`; if that changes no row either, the review is final and the handler answers `200` with it.
+- Every reservation transaction of the gate requires `status = 'running' AND cancel_requested = 0` on the review row; otherwise no reservation is made and the run stops.
+- The final status of a running review is written by one conditional update (`… WHERE status = 'running'`). The first committed final status wins, cancel or completion; only the winner writes the terminal event to the outbox, with the cost of every attempt of the review.
 - A cancel never starts a model call: the gate checks `cancel_requested` before every reservation.
@@ -212,4 +214,4 @@ Quorum and mandatory experts are always the panel's (§3.2). Property tests (Hyp

-- `MoneyAmount`: decimal string ≥ 0, at most six decimals. Costs, estimates, remaining budgets.
-- `PositiveMoneyAmount`: the same pattern, and every representation of zero refused (`"0"`, `"0.0"`, …, `"0.000000"`). `budget_usd`, caps, prices.
+- `MoneyAmount`: decimal string ≥ 0, at most six decimals, no upper bound on the integer part (at most 40 characters). Costs, estimates, remaining budgets: a charge after a level-3 divergence may exceed every cap (§7.4) and must stay representable.
+- `PositiveMoneyAmount`: decimal string > 0, at most six integer digits and six decimals, every representation of zero refused (`"0"`, `"0.0"`, …, `"0.000000"`). `budget_usd`, caps, prices.
 - Arithmetic in `Decimal` at full precision; every amount reserved or charged is rounded up to 0.000001 USD (`ROUND_CEILING`).
@@ -243,3 +245,3 @@ Each attempt records:
 | `actual_usd` | Cost from the provider's usage at the catalogue price; `null` when the usage is unknown |
-| `charged_usd` | Held against the caps: `actual_usd` on a normal settlement; the higher of reserved and actual on `model_mismatch`; `reserved_usd` when the usage is unknown |
+| `charged_usd` | Held against the caps: `reserved_usd` from the reservation's creation until it is settled (`RESERVED` and `DISPATCH_INTENT` rows count in full); `0` once `RELEASED`; `actual_usd` on a normal settlement; the higher of reserved and actual on `model_mismatch` or `usage_overrun`; `reserved_usd` when the usage is unknown |
 | `reconciliation_status` | `not_needed`, `pending`, `reconciled` |
@@ -264,2 +266,3 @@ ChatAnthropic(
     max_tokens=<max_tokens of the node>,
+    effort=<effort of the node>,         # alias of `reasoning_effort`; sets output_config.effort
     max_retries=0,                       # A0007 invariant 4
@@ -272,3 +275,3 @@ structured = client.with_structured_output(<Pydantic schema>, method="json_schem

-`method="json_schema"` is required: the default `function_calling` uses a forced tool call, which A0016 invariant 1 forbids. No `betas`, no `model_kwargs` in v1.
+`method="json_schema"` is required: the default `function_calling` uses a forced tool call, which A0016 invariant 1 forbids. No `betas`, no `model_kwargs` in v1. In `langchain-anthropic` 1.9.3, `ChatAnthropic.reasoning_effort` (alias `effort`) configures `output_config.effort`; without it the model runs at its default effort, so the node's effort would be ignored silently (verified in the package source on 2026-12-23; B2 checks it again for the pinned version).

@@ -280,3 +283,3 @@ An AST check (from B2) refuses in `src/`: `fallbacks`; any string starting with

-The `httpx` transport of `src/areopagus/egress/` receives each attempt's binding from the gate: `attempt_id`, model, `max_tokens`, catalogue and price versions. Before any byte is sent, after LangChain and the SDK have built the request, it refuses unless:
+The `httpx` transport of `src/areopagus/egress/` receives each attempt's binding from the gate: `attempt_id`, model, `max_tokens`, effort, catalogue and price versions. Before any byte is sent, after LangChain and the SDK have built the request, it refuses unless:

@@ -284,3 +287,3 @@ The `httpx` transport of `src/areopagus/egress/` receives each attempt's binding
 - the JSON body has only keys of the allow list: `model`, `max_tokens`, `messages`, `system`, `output_config`, `thinking`, `metadata`, `stream` (checked against the pinned SDK in B2; a key the SDK always sends is added only by a reviewed change of this list);
-- `model` and `max_tokens` equal the binding;
+- `model`, `max_tokens` and `output_config.effort` equal the binding;
 - the `anthropic-beta` header holds only allowed betas; the list is empty in v1;
@@ -305,5 +308,5 @@ Tests (B2), on the fake provider: two concurrent requests for one attempt; a sec

-The model node checks that the returned `model` equals the binding, that no content block has type `fallback`, and that `usage.iterations` holds only the expected message. On a divergence: the expert fails `model_mismatch`; `charged_usd` is the higher of the reservation and the actual cost at the actual model's catalogue price, or the reservation with `UNKNOWN` if that price or the usage is missing; a charge above the reservation counts against the daily caps even beyond them and emits `cap_overrun`; the spend state becomes `RECONCILIATION_REQUIRED` (§6.5).
+The model node checks that the returned `model` equals the binding, that no content block has type `fallback`, that `usage.iterations` holds only the expected message, and that the usage stays within the reserved bounds: `input_tokens + cache_read_input_tokens + cache_creation_input_tokens ≤ input_tokens_bound` and `output_tokens ≤ max_tokens`. On a model divergence the expert fails `model_mismatch`; on a usage beyond a bound it fails `usage_overrun` (event `usage_overrun`). In both cases: `charged_usd` is the higher of the reservation and the actual cost at the actual model's catalogue price, or the reservation with `UNKNOWN` if that price or the usage is missing; a charge above the reservation counts against the daily caps even beyond them and emits `cap_overrun`; the spend state becomes `RECONCILIATION_REQUIRED` (§6.5).

-Tests: B2 (substituted model, `fallback` block, extra iteration, on the fake provider); B3 (settlement above the reservation, `cap_overrun`, `RECONCILIATION_REQUIRED` across a restart).
+Tests: B2 (substituted model, `fallback` block, extra iteration, input usage one token above `input_tokens_bound`, output usage one token above `max_tokens`, on the fake provider, each following this path); B3 (settlement above the reservation, `cap_overrun`, `RECONCILIATION_REQUIRED` across a restart).

@@ -332,3 +335,3 @@ A model is disabled with `enabled: false`: it stays in the catalogue for history

-The bundle is loaded at start-up only in v1. The catalogue is reloaded like the client file (A0004 invariant 5): a valid new file is applied; an invalid one is refused with an event and the previous one stays.
+The bundle is loaded at start-up only in v1. The catalogue is reloaded like the client file (A0004 invariant 5): a valid new file is applied; an invalid one is refused with an event and the previous one stays. A new catalogue is also refused (`catalogue_rejected`) if the active bundle would break a loader invariant against it (§8.4): a referenced model removed, a node's `max_tokens` above the new `max_output_tokens`, a node's effort no longer supported, a declared fallback pair no longer permitted, an input bound removed with the real provider. `enabled: false` stays an accepted change: the gate refuses the model's new reservations (§8.2). So a reload never leaves a bundle that the next start-up would refuse.

@@ -349,2 +352,3 @@ The bundle is loaded at start-up only in v1. The catalogue is reloaded like the
 | Ids unique per collection (panels, experts in a panel, contexts, catalogue models) | | ✓ |
+| `consolidator` reserved: no expert id equals it, so that a node id in model calls, estimates and events names one node | ✓ | |
 | Expert, consolidator and fallback models present in the catalogue | | ✓ |
@@ -382,3 +386,3 @@ The events required by the ADRs are in `observability/README.md`, which also lis
 | `request_rejected` | Level 2 refuses a request | `expert`, `model`, rule |
-| `model_mismatch`, `cap_overrun`, `spend_reconciliation_required` | §7.4, §6.5 | `expert`, `model` (bound), `cost_usd` |
+| `model_mismatch`, `usage_overrun`, `cap_overrun`, `spend_reconciliation_required` | §7.4, §6.5 | `expert`, `model` (bound), `cost_usd` |
 | `idempotency_replayed`, `idempotency_conflict` | §3.3 | `client_id`, `review_id` |
@@ -424,3 +428,3 @@ The sentinel is in every caller-controlled field and in the fake provider's erro
 | S27 | `request_rejected` |
-| S28 | `model_mismatch`, `cap_overrun`, `spend_reconciliation_required` |
+| S28 | `model_mismatch`, `usage_overrun`, `cap_overrun`, `spend_reconciliation_required` |
 | S29 | Failure of `record` |
diff --git a/documentation/process/COMMITTEE_CONTEXT.md b/documentation/process/COMMITTEE_CONTEXT.md
index ef37222..61bf0ae 100644
--- a/documentation/process/COMMITTEE_CONTEXT.md
+++ b/documentation/process/COMMITTEE_CONTEXT.md
@@ -97,3 +97,3 @@ Status: drafts in the plan of Story A1, active when its PR merges. ADR files are
 |---|---|---|
-| A0001 | ADRs per file, numbered, in English | Code and configuration invariants checkable by reading the repository; process invariants marked and naming their proof artefact; numbers never reused; index updated in the same PR |
+| A0001 | ADRs per file, numbered, in English | Code and configuration invariants checkable by reading the repository; process invariants marked and naming their proof artefact; numbers never reused; a changed `active` ADR is superseded by a new ADR, a `draft` ADR is amended in place with a History note (amended by A3); index updated in the same PR |
 | A0002 | Only outbound dependency: the model provider's API, through `langchain-anthropic` on the official `anthropic` SDK | Only `src/areopagus/model/` imports `langchain_anthropic` or `anthropic`. No other LangChain model integration and no `init_chat_model` with a provider chosen at run time. No request field is fetched. The key is read from its file and passed in code, never through an environment variable that LangChain reads implicitly. Provider facts are cited from both the provider's and LangChain's documentation. No MCP endpoint here |
diff --git a/observability/README.md b/observability/README.md
index 9564a1a..215597f 100644
--- a/observability/README.md
+++ b/observability/README.md
@@ -31,3 +31,3 @@ Chain: OpenTelemetry (Python API and SDK, OTLP exporter) → collector → Loki
 | `request_rejected` | The egress transport refuses a model request before sending | `expert`, `model`, rule | A0007 inv. 4; design §7.3 |
-| `model_mismatch`, `cap_overrun`, `spend_reconciliation_required` | The provider answered with another model or extra usage; charge above a cap; spend state set | `expert`, `model`, `cost_usd` | A0007 inv. 4, A0014 inv. 3; design §6.5, §7.4 |
+| `model_mismatch`, `usage_overrun`, `cap_overrun`, `spend_reconciliation_required` | The provider answered with another model, extra iterations or usage beyond the reserved bounds; charge above the attempt's reservation (`cap_overrun`, counted against the daily caps even beyond them); spend state set | `expert`, `model`, `cost_usd` | A0007 inv. 4, A0014 inv. 3; design §6.5, §7.4 |
 | `ledger_recovered` | Start-up recovery of the spend ledger | counts per transition | A0017 inv. 2 |
````

## 7. Question for the committee

1. Do the corrections of §1 resolve the CodeRabbit comments of §3 without contradicting the plan or the ADRs? In particular:
   - the cancellation predicates;
   - the usage-bound check at level 3;
   - the reload refusal;
   - `effort` in the client.
2. Is the A0001 draft exception stated precisely enough, and aligned everywhere it is restated?
3. Is the acceptance of `d380bc59` preserved: no regression in B1, B2, M1–M5, `verdict_reason` or the purge constraints?

---

## Verdict

**Verdict**: `REJECTED` · **Date**: 2026-12-23 · **Committee session**: `1dc167bf` · **Meeting**: not recorded

**Blockers**:
- B1: the ADR status is inconsistent. The dossier says that every ADR is still `draft`, but the index and the committee context say that ADRs become `active` when Story `CVN-N017-EA-S01` merges, and it has merged. This puts the in-place amendments of A0001, A0008 and A0014 in question.

Non-blocking:
- M1: check `cancel_requested = 0` again in the `DISPATCH_INTENT` transaction, and test the interleaving.
- M2: `minItems: 1` on `Estimate.input_bounds`, with a coverage test.
- M3: a calendar check of `verified_on` by the loader, with a negative test (`2026-02-31`).

The CodeRabbit corrections and the non-regression of `d380bc59` were otherwise accepted.

**Owner decision**: 2026-12-23: A0001–A0017 remain `draft` until an explicit owner activation recorded in the ADR and the index; merging a Story activates nothing; the in-place amendments are valid. Applied in revision 4.

**Waiver**: None.
