# PR review — `CVN-N017-EA-S03` — PR #11 — revision 4, differential

**Story**: `CVN-N017-EA-S03` · **PR**: #11 · **Plan**: `documentation/reviews/2026-12-23-CVN-N017-EA-S03-design-api-contract-plan.md` (`PASSED`, `e1075af4`) · **Date**: 2026-12-23
**Reviewed base**: `dfdc4d75eee151dfd0b2309904d3ba04e77aeaff` (the PR's base) · **Previously reviewed**: `4ca4fcc`, session `1dc167bf`, `REJECTED` (dossier `…-pr-review-r3.md`) · **Reviewed content tree**: `e601055eec439bd5b4b2149f0a0904803c4962a7` · **Revision**: 4.

These corrections are committed after the review, in a commit with exactly this tree: `git rev-parse <commit>^{tree}` gives it. The commit that adds this dossier follows, with no other change, and is the reviewed head of the evidence block.

> Self-contained and public (A0012 invariant 4). This review is **differential**: it covers only the changes from `4ca4fcc` to the tree above.
> - `d380bc59` (`PASSED`) accepted the content up to `608a918`.
> - `1dc167bf` accepted the CodeRabbit corrections up to `4ca4fcc`, except its blocker B1.
>
> Both acceptances stand if the changes below leave their content intact; §3 checks this. The text above `## Verdict` is digested into the `committee_review` evidence block.

## 1. What changed since `4ca4fcc`

There are 7 files. No code, no dependency, no workflow, no script.

- **B1, ADR status, by owner decision on 2026-12-23.** The decision has three parts:
  - A0001–A0017 remain `draft`;
  - an ADR becomes `active` only by an explicit owner decision recorded in its History line and in the index, and merging a Story activates nothing;
  - the in-place amendments of A0001, A0008, A0009 and A0014 are valid.

  The rule "`draft` until the PR of `CVN-N017-EA-S01` merges, then `active`" is removed from `documentation/adr/index.md` and from `COMMITTEE_CONTEXT.md` (§2 status line). Both now state the rule and the decision. A0001 invariant 2 adds the activation rule, and its History line records the decision.
- **M1, cancel between reservation and send** (design §4.2, §7.3). The conditional `RESERVED → DISPATCH_INTENT` update now also requires `EXISTS (… reviews … status = 'running' AND cancel_requested = 0)`. A cancel committed after the reservation therefore stops the call: the row goes `RESERVED → RELEASED` and no request leaves. B2 test: a cancel committed between the reservation and the dispatch intent leaves no request at the fake provider and a `RELEASED` row.
- **M2, `Estimate.input_bounds`.** `minItems: 1`. A B1 test checks that the entries cover exactly every node and model pair, declared fallbacks included.
- **M3, `verified_on`.** The schema keeps the shape `pattern`, and the loader checks that the date exists on the calendar, with a negative test on `2026-02-31` (design §8.4). The schema description says so.
- **Record.** The R3 dossier is added with its `REJECTED` verdict block and the owner decision. Its text above `## Verdict` is unchanged: digest `d5976c8b…`, as recomputed by `1dc167bf`.

## 2. Tests and evidence

- **Validators**:
  - `openapi-spec-validator` 0.9.0: `OK`.
  - `check-jsonschema` 0.40.0 `--check-metaschema` on both schemas: `ok`.
- **Local checks**: `pre-commit run --all-files`, the hygiene checks (`adr-index`, `policy-render` included) and the 114 script tests pass.
- **Proofs**: the same uncommitted script, run again. P1–P22 give the same results as on `4ca4fcc`. The new controls:

| # | Check | Expected | Result |
|---|---|---|---|
| P23a | `Estimate` with an empty `input_bounds` | FAIL | FAIL |
| P23b | Catalogue with `verified_on` `2026-02-31` against the schema | PASS (shape only; the loader refuses it) | PASS |

  In total, 104 of 105 cases give the expected result; the one difference is still P2, the validator gap covered by P15.

## 3. Non-regression

- The contract changes only by `minItems: 1` and one schema description.
- The design changes only by one stricter dispatch condition and two test or loader rows.
- No other contract or design element accepted by `d380bc59` or `1dc167bf` changes. That covers B1, B2, M1–M5, `verdict_reason`, purge, the cancellation predicates, `usage_overrun`, reload and money.
- The A0008 and A0014 amendments are unchanged; their validity now rests on the recorded `draft` decision.

## 4. Departures

The ADR status decision is an owner decision, not in the plan. It is recorded in A0001, in the index and in `COMMITTEE_CONTEXT.md`. The plan dossier is unchanged.

## 5. The diff

`git diff -U1 4ca4fcc e601055eec43 -- . ':!documentation/reviews'`. The `trailing-whitespace` hook removes the single space of blank context lines; apart from that, the text below is that command's output byte for byte:

````diff
diff --git a/api/openapi.yaml b/api/openapi.yaml
index 94938e5..9becadd 100644
--- a/api/openapi.yaml
+++ b/api/openapi.yaml
@@ -763,2 +763,3 @@ components:
           type: array
+          minItems: 1
           items:
diff --git a/api/schemas/model-catalogue.schema.json b/api/schemas/model-catalogue.schema.json
index 85ef71b..a061f05 100644
--- a/api/schemas/model-catalogue.schema.json
+++ b/api/schemas/model-catalogue.schema.json
@@ -75,3 +75,3 @@
         "source": { "type": "string", "minLength": 1, "maxLength": 300 },
-        "verified_on": { "type": "string", "format": "date", "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$" }
+        "verified_on": { "description": "Shape checked here; calendar validity (2026-02-31 refused) is checked by the loader.", "type": "string", "format": "date", "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$" }
       }
diff --git a/documentation/adr/A0001-adrs-file-numbered-written-english.md b/documentation/adr/A0001-adrs-file-numbered-written-english.md
index 0e92dc6..e41ecfa 100644
--- a/documentation/adr/A0001-adrs-file-numbered-written-english.md
+++ b/documentation/adr/A0001-adrs-file-numbered-written-english.md
@@ -6,3 +6,3 @@
 **Supersedes**: none · **Superseded by**: none
-**History**: New. Invariant 2 amended by `CVN-N017-EA-S03`: superseding applies to `active` ADRs; a `draft` ADR is amended in place with a History note (owner decision, 2026-12-23).
+**History**: New. Invariant 2 amended by `CVN-N017-EA-S03`: superseding applies to `active` ADRs; a `draft` ADR is amended in place with a History note; activation needs an explicit owner decision (owner decisions, 2026-12-23).

@@ -19,3 +19,3 @@ One Markdown file per decision in `documentation/adr/`, named `A<NNNN>-<kebab-sl
 1. Each ADR has an `Invariants` section. Each item is either a code or configuration invariant, checkable by reading the repository, or a process invariant marked *(process)*, which names its proof artefact: a CI check, a PR record (including the owner's review recorded on the PR), a runbook record or a dossier.
-2. Numbers are never reused or renumbered. A changed decision of an `active` ADR is a new ADR that supersedes the old one. A `draft` ADR may be amended in place: its History line names the Story and the decision that amended it, and the index records the amendment *(process: owner review; deletions and renames are visible to `adr_index`)*.
+2. Numbers are never reused or renumbered. A changed decision of an `active` ADR is a new ADR that supersedes the old one. A `draft` ADR may be amended in place: its History line names the Story and the decision that amended it, and the index records the amendment. An ADR becomes `active` only by an owner decision recorded in its History line and in the index; merging a Story activates nothing *(process: owner review; deletions and renames are visible to `adr_index`)*.
 3. The index lists exactly the ADR files (CI: `adr_index`), and a PR that changes an ADR also changes the index and `COMMITTEE_CONTEXT.md` (CI: G4).
diff --git a/documentation/adr/index.md b/documentation/adr/index.md
index 973d9dc..bd899bb 100644
--- a/documentation/adr/index.md
+++ b/documentation/adr/index.md
@@ -2,3 +2,3 @@

-One file per decision (A0001). Status `draft` until the PR of Story `CVN-N017-EA-S01` merges, then `active`. A0009 invariant 1 was amended in wording by `CVN-N017-EA-S02` (example environment file renamed `env.example`). A0008 invariant 3 (`review_cancelled` terminal event) and A0014 invariant 3 (prices and input bounds from the approved model catalogue; no paid call without a verified input bound) were amended by `CVN-N017-EA-S03`. A0001 invariant 2 was amended by `CVN-N017-EA-S03`: superseding applies to `active` ADRs; a `draft` ADR is amended in place with a History note.
+One file per decision (A0001). ADRs remain `draft` until an owner decision, recorded in the ADR's History line and in this index, activates them; merging a Story does not activate an ADR. A `draft` ADR may be amended in place with a History entry; an `active` ADR is changed only by a superseding ADR (A0001 invariant 2). Owner decision of 2026-12-23 (`CVN-N017-EA-S03`): A0001–A0017 remain `draft`, and the in-place amendments listed below are valid. A0009 invariant 1 was amended in wording by `CVN-N017-EA-S02` (example environment file renamed `env.example`). A0008 invariant 3 (`review_cancelled` terminal event) and A0014 invariant 3 (prices and input bounds from the approved model catalogue; no paid call without a verified input bound) were amended by `CVN-N017-EA-S03`. A0001 invariant 2 was amended by `CVN-N017-EA-S03`: superseding applies to `active` ADRs; a `draft` ADR is amended in place with a History note.
 CI checks that this list equals the set of `A*.md` files (`adr_index`); a PR that changes an ADR also changes this index and `documentation/process/COMMITTEE_CONTEXT.md` (G4).
diff --git a/documentation/design/areopagus.md b/documentation/design/areopagus.md
index 721b68a..f28dbb9 100644
--- a/documentation/design/areopagus.md
+++ b/documentation/design/areopagus.md
@@ -126,3 +126,3 @@ Acceptance (B5): a replay after the panel was removed from the bundle and the ca

-`POST /v1/estimates` takes the review body, applies steps 1–6, 8 and 10 (no `Idempotency-Key`: an estimate creates nothing), and computes `low_usd` (every expert and the consolidator at the input bound only, no output) and `high_usd` (the worst case the gates would reserve: input bound plus `max_tokens` at the highest applicable price, for every node including declared fallbacks). The response returns, for each node and model, the `input_tokens_bound` used (`Estimate.input_bounds`). No review, no reservation, no scan, no model call, no provider token counting (plan D4).
+`POST /v1/estimates` takes the review body, applies steps 1–6, 8 and 10 (no `Idempotency-Key`: an estimate creates nothing), and computes `low_usd` (every expert and the consolidator at the input bound only, no output) and `high_usd` (the worst case the gates would reserve: input bound plus `max_tokens` at the highest applicable price, for every node including declared fallbacks). The response returns, for each node and model, the `input_tokens_bound` used (`Estimate.input_bounds`, at least one entry). Test (B1): the entries cover exactly every node and model pair of the estimate, declared fallbacks included. No review, no reservation, no scan, no model call, no provider token counting (plan D4).

@@ -157,3 +157,3 @@ The same constraints apply to `Review` and `ReviewSummary`, which both carry `ca
 - The final status of a running review is written by one conditional update (`… WHERE status = 'running'`). The first committed final status wins, cancel or completion; only the winner writes the terminal event to the outbox, with the cost of every attempt of the review.
-- A cancel never starts a model call: the gate checks `cancel_requested` before every reservation.
+- A cancel never starts a model call: the gate checks `cancel_requested` before every reservation, and the dispatch intent checks it again in the same update that authorises the send (§7.3).
 - A cancel never releases a reservation in `DISPATCH_INTENT`. A call in flight is waited for up to its timeout; its row becomes `SETTLED` or `UNKNOWN`, and its cost is part of the cancelled review's cost.
@@ -292,3 +292,3 @@ The `httpx` transport of `src/areopagus/egress/` receives each attempt's binding

-Then the transport performs `RESERVED → DISPATCH_INTENT` as one conditional update (`UPDATE ledger SET state = 'DISPATCH_INTENT' … WHERE attempt_id = ? AND state = 'RESERVED'`), committed before sending. Only the request whose update changed one row sends. Every other request for the attempt (concurrent duplicate, SDK retry, middleware retry, request after a timeout or after settlement) finds no `RESERVED` row and is refused without touching the ledger.
+Then the transport performs `RESERVED → DISPATCH_INTENT` as one conditional update, committed before sending, that also checks the review: `UPDATE ledger SET state = 'DISPATCH_INTENT' … WHERE attempt_id = ? AND state = 'RESERVED' AND EXISTS (SELECT 1 FROM reviews WHERE review_id = ? AND status = 'running' AND cancel_requested = 0)`. A cancel committed between the reservation and the send therefore stops the call: the row goes `RESERVED → RELEASED` and no request leaves. Only the request whose update changed one row sends. Every other request for the attempt (concurrent duplicate, SDK retry, middleware retry, request after a timeout or after settlement) finds no `RESERVED` row and is refused without touching the ledger.

@@ -304,3 +304,3 @@ Invariant: **at most one provider request per attempt**, exactly one once the se

-Tests (B2), on the fake provider: two concurrent requests for one attempt; a second request after a timeout of the first; a second request after settlement; a crash after `DISPATCH_INTENT` and before the response. In each case at most one request reaches the fake provider, and the duplicate leaves the first request's ledger state unchanged.
+Tests (B2), on the fake provider: a cancel committed after the reservation and before the dispatch intent (no request reaches the fake, the row is `RELEASED`); two concurrent requests for one attempt; a second request after a timeout of the first; a second request after settlement; a crash after `DISPATCH_INTENT` and before the response. In each case at most one request reaches the fake provider, and the duplicate leaves the first request's ledger state unchanged.

@@ -353,2 +353,3 @@ The bundle is loaded at start-up only in v1. The catalogue is reloaded like the
 | `consolidator` reserved: no expert id equals it, so that a node id in model calls, estimates and events names one node | ✓ | |
+| `verified_on` is a real calendar date, not only its shape (`2026-02-31` refused; negative test) | | ✓ |
 | Expert, consolidator and fallback models present in the catalogue | | ✓ |
diff --git a/documentation/process/COMMITTEE_CONTEXT.md b/documentation/process/COMMITTEE_CONTEXT.md
index 61bf0ae..e4e57bf 100644
--- a/documentation/process/COMMITTEE_CONTEXT.md
+++ b/documentation/process/COMMITTEE_CONTEXT.md
@@ -93,3 +93,3 @@ documentation/                   adr, design, process, reviews, runbooks, templa

-Status: drafts in the plan of Story A1, active when its PR merges. ADR files are named `A<NNNN>-<slug>.md`. The full text is in the repository; this summary lists what a reviewer should hold a dossier to.
+Status: `draft`. ADRs remain `draft` until an owner decision, recorded in the ADR's History line and in the index, activates them; merging a Story does not activate an ADR. A `draft` ADR may be amended in place with a History entry; an `active` ADR is changed only by a superseding ADR. Owner decision of 2026-12-23 (A3): A0001–A0017 remain `draft`, and the amendments of A0001, A0008, A0009 and A0014 made in place are valid. ADR files are named `A<NNNN>-<slug>.md`. The full text is in the repository; this summary lists what a reviewer should hold a dossier to.

````

## 6. Question for the committee

1. Does the recorded owner decision on ADR status close B1 of `1dc167bf`? Is it now stated consistently in A0001, the index and `COMMITTEE_CONTEXT.md`?
2. Do the M1–M3 corrections answer the recommendations, without regression of what `d380bc59` and `1dc167bf` accepted?

---

## Verdict

**Verdict**: `PASSED` · **Date**: 2026-12-23 · **Committee session**: `dbf7c591` · **Meeting**: not recorded

**Blockers**: None. B1 of `1dc167bf` is closed by the explicit owner decision, which A0001, the index and the committee context state consistently. M1–M3 are closed.

Non-blocking precision for the implementation: the effective cancellation boundary is the commit of `DISPATCH_INTENT`. A cancel committed after it can still precede the physical send of the HTTP request.

The verdict applies to the reviewed content tree `e601055eec439bd5b4b2149f0a0904803c4962a7`; the correspondence of the committed tree is checked at commit. Sessions: `10ef2359` (`REJECTED`), `d380bc59` (`PASSED`), `1dc167bf` (`REJECTED`), `dbf7c591` (`PASSED`), all manual.

**Owner decision**: ADR activation policy confirmed: A0001–A0017 remain `draft`, and the previous in-place amendments are explicitly validated.

**Waiver**: None.
