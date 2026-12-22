# A0017 — The review store: SQLite on one volume, one writer, admission queue, spend ledger, explicit lifecycle

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New in revision 4 (D12), completed in revisions 5 and 6.

## Context

The store holds dossiers, findings, spend, reservations, idempotency keys and the admission queue. The framing chose SQLite on a persistent volume with one replica (framing §5.3, H3). PostgreSQL would be premature at this volume.

## Decision

One SQLite database through the standard `sqlite3` module, on a PersistentVolumeClaim, written only by the single Areopagus pod, in `src/areopagus/store/`. Writes are serialised through one connection owned by the store.

## Invariants

1. Only `src/areopagus/store/` opens the database. WAL mode, an explicit `busy_timeout`, and every multi-row change in one transaction; reservations, admissions and claims use `BEGIN IMMEDIATE`.
2. **Spend ledger.** Each model call attempt has a row: `RESERVED` (amount held, nothing sent) → `DISPATCH_INTENT` (amount held; the request **may** have been sent) → `SETTLED` (actual cost from the provider's usage) or `UNKNOWN` (usage never received: full amount held until the owner reconciles it against the provider's usage report); `RESERVED` → `RELEASED` only when the call was certainly not sent. **`DISPATCH_INTENT` is durably committed before any network operation that could submit the request; no provider request starts while its row is `RESERVED`.** Recovery at start-up, for every state: `RESERVED` → `RELEASED` (nothing was sent); `DISPATCH_INTENT` → `UNKNOWN` (it may have been sent: conservative); `SETTLED`, `RELEASED`, `UNKNOWN` unchanged. Daily spend is the sum of held and settled amounts per UTC day. Tests crash the process at each transition on the fake provider.
3. The schema has a version table. Migrations are forward-only, run at start-up, and each is backward compatible with the previous image; otherwise the runbook's rollback is a restore.
4. **Admission and idempotency.** One `BEGIN IMMEDIATE` transaction checks capacity (503 `queue_full` if full), inserts the `Idempotency-Key` (unique per client) and creates the `queued` review; the `202` is sent after the commit, and only then is the worker notified. A worker claims a review with one conditional update `queued → running`; a lost notification is covered by a periodic scan of `queued` rows. The body is compared after canonicalisation (JSON keys sorted, no insignificant whitespace). Same key and body: the existing review is returned, whatever its status. Same key, different body: 409. A key expires 24 hours after its review reaches a final status, never before. At start-up, `queued` and `running` reviews become `failed`, code `interrupted` (A0007 invariant 5). Tests cover concurrent submissions with one key, a lost notification, a failed commit and simultaneous saturation.
5. **Retention**, from configuration: artifact, question, title, findings, consolidation text and blocker titles 90 days; verdict, blocker counts and categories, costs, metrics and versions kept longer (default two years); idempotency keys as in invariant 4; backups 30 days. Purging is a scheduled task in the process, emitting counts only.
6. **Backup and restore.** A daily online backup with SQLite's backup API (consistent under WAL), encrypted with a key held by the owner outside the cluster, written to a second volume in the namespace (A0003 invariant 11). RPO 24 hours, RTO 4 hours. After a restore, before reads are reopened: expired data is purged, and today's service and client spend is set to the daily caps until the owner reconciles it with the provider's usage report, so a restore never gives back budget. *(process: the runbook records a restore test with open reservations before go-live and after each schema change.)*
7. A full volume, a failed write of the `record` node, or a failed integrity check (`PRAGMA quick_check` at start-up) stops admissions (503 `store_unavailable`) and emits an event; the database is never truncated or recreated; recovery follows the runbook's reconciliation procedure.
8. The database never leaves the namespace except as an encrypted backup copied by the owner, and is never committed (A0009).

## Alternatives rejected

PostgreSQL (framing Q5); an in-memory queue as the source of truth; keeping artifacts and findings forever; releasing reservations on restart; writing the dispatch state after sending.

## Consequences

One replica and short outages at rollout (A0003 invariant 10). A crash between the dispatch-intent commit and the send leaves a conservative `UNKNOWN`. Unreconciled `UNKNOWN` rows reduce the day's budget until the owner acts.

## Rollback

Superseding ADR; data moves by export and import.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
