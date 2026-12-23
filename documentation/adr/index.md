# Architecture decision records

One file per decision (A0001). ADRs remain `draft` until an owner decision, recorded in the ADR's History line and in this index, activates them; merging a Story does not activate an ADR. A `draft` ADR may be amended in place with a History entry; an `active` ADR is changed only by a superseding ADR (A0001 invariant 2). Owner decision of 2026-12-23 (`CVN-N017-EA-S03`): A0001–A0017 remain `draft`, and the in-place amendments listed below are valid. A0009 invariant 1 was amended in wording by `CVN-N017-EA-S02` (example environment file renamed `env.example`). A0008 invariant 3 (`review_cancelled` terminal event) and A0014 invariant 3 (prices and input bounds from the approved model catalogue; no paid call without a verified input bound) were amended by `CVN-N017-EA-S03`. A0001 invariant 2 was amended by `CVN-N017-EA-S03`: superseding applies to `active` ADRs; a `draft` ADR is amended in place with a History note.
CI checks that this list equals the set of `A*.md` files (`adr_index`); a PR that changes an ADR also changes this index and `documentation/process/COMMITTEE_CONTEXT.md` (G4).

| ADR | Title | Status |
|---|---|---|
| [A0001](A0001-adrs-file-numbered-written-english.md) | ADRs are per-file, numbered, and written in English | draft |
| [A0002](A0002-areopagus-api-service-outbound-dependency.md) | Areopagus is an API service; its only outbound dependency is the model provider's API, reached through `langchain-anthropic` and the provider's official SDK | draft |
| [A0003](A0003-areopagus-runs-owners-cluster-dedicated.md) | Areopagus runs on the owner's cluster in a dedicated, isolated namespace; egress only to DNS, the collector and the model API | draft |
| [A0004](A0004-caller-authentication-mandatory-client-keys.md) | Caller authentication is mandatory; per-client keys, scopes and budgets; no code path issues keys | draft |
| [A0005](A0005-panels-prompts-contexts-private-live.md) | Panels, prompts and contexts are private and live outside this repository; the API never returns them, and outputs are checked for disclosure | draft |
| [A0006](A0006-minimal-exact-pinned-dependencies-release.md) | Minimal, exact-pinned dependencies; no release automation; Actions pinned by SHA | draft |
| [A0007](A0007-silent-fallback.md) | No silent fallback | draft |
| [A0008](A0008-structured-logging-artifact-question-prompt.md) | Structured logging; no artifact, question, prompt or finding content anywhere in telemetry | draft |
| [A0009](A0009-public-repository-hygiene.md) | Public repository hygiene | draft |
| [A0010](A0010-story-driven-process-gated-reviews.md) | Story-driven process with gated reviews | draft |
| [A0011](A0011-openproject-orchestrator-identifiers-areopagus-itself.md) | OpenProject is the orchestrator; identifiers only; Areopagus itself never contacts it | draft |
| [A0012](A0012-committee-reviews-apply-this-repository.md) | Committee reviews apply to this repository too; until Areopagus v1 is live, through the existing governance tooling | draft |
| [A0013](A0013-full-observability-chain-fail-closed.md) | Full observability chain, fail-closed; no new model call while the export path is unavailable | draft |
| [A0014](A0014-reviews-asynchronous-jobs-deterministic-verdict.md) | Reviews are asynchronous jobs with a deterministic verdict rule and capped spend | draft |
| [A0015](A0015-submitted-artifacts-untrusted-pre-flight.md) | Submitted artifacts are untrusted: pre-flight scan before leaving the cluster, injection-resistant review | draft |
| [A0016](A0016-review-engine-langgraph-graph-over.md) | The review engine is a LangGraph graph over LangChain chat models; nodes are this repository's code; LangSmith only disabled, no LangGraph Platform, no tools for experts | draft |
| [A0017](A0017-review-store-sqlite-volume-writer.md) | The review store: SQLite on one volume, one writer, admission queue, spend ledger, explicit lifecycle | draft |
