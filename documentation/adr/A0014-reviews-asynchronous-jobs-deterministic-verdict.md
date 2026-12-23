# A0014 — Reviews are asynchronous jobs with a deterministic verdict rule and capped spend

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New. Revised in revisions 4, 5 and 6 after the committee and owner reviews. Invariant 3 amended by `CVN-N017-EA-S03`: prices and input bounds come from the approved model catalogue, not from the panel, and no paid call runs without a verified input bound (owner decision, plan of A3, Q5 and D6).

## Context

A review takes minutes and spends money. The verdict must not be the free text of a model that has just read an untrusted artifact, and the consolidator is such a model: it must not be able to make an expert's blocker disappear, by dropping it, renaming it or lowering its severity.

## Decision

- `POST /v1/reviews` returns `202` and an id; callers poll. **SQLite is the authoritative admission queue** (A0017 invariant 4); an in-process asyncio notification wakes the worker and is an optimisation only. Each review is one run of the LangGraph graph (A0016).
- **Two independent dimensions.** `status`: `queued → running → completed | failed | cancelled`, and `queued → failed | cancelled`. `verdict` exists only when `status` is `completed`: `PASSED`, `REJECTED` or `INCONCLUSIVE`.
- **Findings.** The code assigns every expert finding an id (`<expert>-<n>`), never the model. The consolidator returns items, each listing the expert finding ids it covers, and a `dismissed` list of expert blocker ids, each with a reason. The code keeps the original and the consolidated severity.
- **Two kinds of consolidator defect.** An output that does not validate against its schema, or that the screen rejects (A0015 invariant 10), is a **consolidator failure**. An output that validates but whose mapping is wrong (an unknown id, an id both covered and dismissed, a dismissal without a reason, an expert blocker neither covered nor dismissed) is a **mapping defect**.
- An **established blocker** is a finding of severity `blocker` reported by an expert whose output passed validation and screening.
- **Verdict rule**, in this order (stricter than framing §5.4, D13):
  1. `REJECTED` if any expert reported a `manipulation_attempt`; or a consolidated item has severity `blocker`; or any established blocker is not validly dismissed, whatever the severity of the item that covers it; or a mapping defect involves an established blocker, including a blocker both covered and dismissed;
  2. else `INCONCLUSIVE` if the quorum is not reached, a mandatory expert failed, the consolidator reports `insufficient_evidence`, an established blocker was validly dismissed, or the mapping has another defect;
  3. else `PASSED`.
- If the consolidator fails, the code still holds the experts' findings: the review is `completed` with `REJECTED` if any expert reported an established blocker or a `manipulation_attempt`, and `failed` otherwise.
- **Decision table** (normative; one table-driven test per row):

  | Situation | Result |
  |---|---|
  | No expert succeeds | `failed`, no verdict |
  | Consolidator fails, an established blocker or `manipulation_attempt` exists | `REJECTED` |
  | Consolidator fails, no blocker and no `manipulation_attempt` | `failed`, no verdict |
  | An expert reports `manipulation_attempt` | `REJECTED` |
  | An established blocker covered by a lower-severity item, not dismissed | `REJECTED` |
  | An established blocker both covered and dismissed | `REJECTED` |
  | An established blocker validly dismissed, no other blocker | `INCONCLUSIVE` |
  | Quorum not reached, an established blocker | `REJECTED` |
  | Quorum not reached, no blocker | `INCONCLUSIVE` |
  | A mandatory expert failed, no blocker | `INCONCLUSIVE` |
  | An expert's output rejected by the screen | that expert `failed`, counted against the quorum |
  | Quorum reached, a non-mandatory expert failed, no blocker | verdict computed, the failure listed |

- **Cancellation** (`POST /v1/reviews/{id}:cancel`, scope `reviews:cancel`, the client's own reviews only): idempotent; a `queued` review becomes `cancelled` at once; a `running` one stops at the next node boundary, and a call already sent is waited for or timed out, its reservation settled or kept `UNKNOWN` (A0017); a review already in a final state is returned unchanged (200). Cancellation and completion race through one conditional update in SQLite: the first committed final status wins.
- v1 keeps the interface of the current committee (framing §4.5). Cancellation is in framing Epic B5.
- Four cost caps, the lowest wins: request, panel, client daily, service daily.

## Invariants

1. The verdict is computed by a versioned rule in `src/areopagus/engine/`, in a node that makes no model call, from the experts' structured findings, the consolidated items and their mappings, the quorum, the mandatory experts and the `insufficient_evidence` flag. No model output field is copied into `verdict`. Property: **if any established blocker or `manipulation_attempt` exists, the review is never `PASSED`**. A property-based test (Hypothesis) generates findings, items, mappings, dismissals, quorums, mandatory experts, expert failures, `insufficient_evidence` and adversarial consolidator outputs, and asserts the property and its monotonicity (adding a blocker never improves the verdict). Example tests cover every row of the decision table, and tests of the plumbing check id assignment, state extraction and the export.
2. Quorum and mandatory experts are panel settings; the default quorum is all experts (framing H4). A failed expert is listed with its code.
3. Spend is capped by reservation (ledger in A0017). Every model call has an explicit `max_tokens`, and the SDK runs with `max_retries=0` (A0007 invariant 4). Before each call, the gate reserves a worst case: an input bound over the **full rendered provider request** (private prompt, context, delimiters, artifact, expert findings, structured-output schema) plus a fixed provider-overhead margin, plus `max_tokens` of output, at the highest applicable price of the **approved model catalogue** (cache writes included). The catalogue is server configuration owned by the owner, outside the bundle; a bundle cannot authorise a model, set a price or weaken an input bound. Amounts are `Decimal`; days are UTC; the catalogue and price versions are recorded with each reservation. The reservation is taken atomically against all four caps (`BEGIN IMMEDIATE`) or the review stops with `budget_exceeded`. A reservation is never released because a call timed out, a review failed or the process restarted: when actual usage cannot be established, the full reservation stays charged until reconciled.
   **The input bound is a B2 exit criterion.** B2 must establish, for each allowed model, a bound documented by the provider or a conservative bound justified by the provider's tokenizer documentation, not only an empirical check on a corpus (which is a test, not a proof). **No paid model call runs without a verified input bound and an approved price**: a model without a bound can run only against the fake provider.
4. `budget_usd` in a request can lower, never raise, a cap.
5. `Idempotency-Key` is required on creation (A0017 invariant 4).
6. No webhook or callback in v1.
7. Verdict rule, panel and price-table versions, and for each call the model id returned by the provider, are recorded in every result.
8. The `committee-session` export is a mapping of a `completed` review, with `engine: "areopagus"` and `export_version: 1`. Fields that only today's engine produces are present with explicit empty values, never invented. A review that is not `completed` is not exportable (409). Its consumer is the governance tooling's meeting logging; the dossier's verdict line, checked by G3, is written by the owner from the export. A contract test validates every export against the schema of A3; consumer tests are part of Epic D.
9. Every model call has a timeout and every review a total timeout, from configuration. Admission beyond the queue capacity answers 503 `queue_full`.

## Alternatives rejected

Synchronous HTTP; a model-decided verdict; a verdict from consolidated items only (revision 3); coverage without severity preservation (revision 4); a consolidator failure that discards the experts' blockers (revision 5); SDK retries; checking spend only between calls; releasing reservations on failure; an in-memory queue as the source of truth (revision 5: a commit and an enqueue cannot be atomic).

## Consequences

Callers poll. One manipulated expert can still stay silent: other experts, mandatory experts and the code rule are the controls; residual in `SECURITY.md`. A consolidator can still move `REJECTED` to `INCONCLUSIVE` by a recorded dismissal, which blocks like `REJECTED` (A0012) until the owner decides. Reservations are conservative.

## Rollback

Superseding ADR.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
