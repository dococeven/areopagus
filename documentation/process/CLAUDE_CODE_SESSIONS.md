# Claude Code sessions

Prompts to start the next Stories, and the obligations each later Story carries from the plan of A1 (`documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, §11 and §12). Replace `<id>`, `<n>` and dates with the values the owner gives. Each prompt is self-contained.

## Story A2 — GitHub settings, CodeRabbit, governance wiring

```text
We start Story <A2 id> (wp#<n>, issue #<n>) of the Areopagus repository: GitHub settings,
CodeRabbit and local governance wiring. Areopagus is governance only, no code yet.

Read first: CLAUDE.md, documentation/process/STORY_WORKFLOW.md, GITHUB_SETUP.md,
GOVERNANCE_TOOLING.md, COMMITTEE_CONTEXT.md, the "Carried obligations" for A2 in
documentation/process/CLAUDE_CODE_SESSIONS.md, .github/guardrails/policy.toml and
.github/workflows/pr-workflow-guardrails.yml.

Write the plan dossier from documentation/templates/TEMPLATE_plan_dossier.md. It covers:
- the settings of GITHUB_SETUP.md, applied by the owner (you never call gh api on rulesets or
  branch protection, never merge, never push to main): required checks guardrails, repo-hygiene,
  qa; squash only; ruleset on main; no required CODEOWNERS approval; Dependabot alerts on, no
  update PRs; secret scanning and push protection on;
- the guardrail workflow evaluating the applicable policy (base branch) and the candidate policy,
  with the differential test of the carried obligations;
- whether a ruleset can require the guardrail workflow from the default branch (R10), verified in
  GitHub's current documentation with link and date;
- CodeRabbit installation; the private .governance.mk (GOV_DIR) and make obs-check for service
  areopagus, without naming the governance tooling or its location in any file.
Verified facts cite links and dates. Mark departures. Nothing may name a host, cluster, registry,
another repository or a key; examples use example.invalid. Then stop: the dossier goes to the
committee before any implementation.
```

## Story A3 — Design document and API contract

```text
We start Story <A3 id> (wp#<n>, issue #<n>) of the Areopagus repository: the design document
documentation/design/areopagus.md, the contract api/openapi.yaml (OpenAPI 3.1, written by hand)
and the bundle schema. No application code, no pyproject.toml (they arrive in B1).

Read first: CLAUDE.md, documentation/adr/ (A0001-A0017), COMMITTEE_CONTEXT.md,
observability/README.md, the "Carried obligations" for A3 in
documentation/process/CLAUDE_CODE_SESSIONS.md.

Write the plan dossier from documentation/templates/TEMPLATE_plan_dossier.md. It covers: the
endpoints, scopes (including reviews:cancel), problem+json codes, Idempotency-Key, the review
lifecycle and the A0014 decision table; the committee-session export schema; the bundle schema
(panels, contexts, price table, allowed models, quorum, mandatory experts); the event names the
ADRs leave open; the failure paths of the A0008 sentinel test; the names of the provider
parameters banned by A0007 invariant 4. ADRs state decisions; patterns, versions and parameters
go to the design document. api/ is a code and sensitive path: the PR needs a committee pr_review.
Verify every FastAPI, LangChain, LangGraph and provider fact in their documentation, with links
and dates. Mark departures. Nothing private in any file. Then stop for the committee.
```

## Story B1 — Skeleton

```text
We start Story <B1 id> (wp#<n>, issue #<n>) of the Areopagus repository: the first code.
Configuration, observability gates, client-key authentication, the HTTP server (FastAPI on
uvicorn), GET /v1/panels and /v1/contexts on the synthetic bundle, contract tests; and
pyproject.toml, uv.lock and every pin.

Read first: CLAUDE.md, documentation/adr/ (A0001-A0017), documentation/design/areopagus.md,
api/openapi.yaml, observability/README.md, .github/guardrails/policy.toml (allowed dependencies),
the "Carried obligations" for B1 in documentation/process/CLAUDE_CODE_SESSIONS.md.

Write the plan dossier from documentation/templates/TEMPLATE_plan_dossier.md. Re-check on PyPI,
with dates, every version recorded in the A1 plan (§2 fact 6) before pinning: Python 3.14.11,
uv 0.14.0, exact == pins and a hash-locked uv.lock, public PyPI only. Verify LangChain,
LangGraph, FastAPI and OpenTelemetry behaviour for the pinned versions in their documentation
before relying on it. Remove the visible skip of qa and the lint/typecheck hooks, and repeat
step 2 of the A1 test plan with real code. No test calls the real model API or needs a real key.
Every path under src/areopagus/ is sensitive: the PR needs a committee pr_review with the
evidence block. Mark departures. Then stop for the committee.
```

## Carried obligations

Copy each list into the Story when it is created and into its plan dossier as acceptance criteria. Every item is planned, not executed. Source: plan of A1, §11 (revision 4 reviews) and §12 (revision 5 reviews); a few other exit criteria of the plan are listed under "Also" with their section.

### A2

- [ ] Identity model and event types applied: required checks, no required approval; `pull_request` types list in force (§11, `test_rules.py`; §7 step 4).
- [ ] Guardrails judge themselves: applicable and candidate policy; the differential test (§11).
- [ ] Break-glass procedure in force after A2; liveness proofs kept as committed tests (§11, `test_rules.py`).
- [ ] Differential test recorded: a candidate policy dropping a G5 obligation, a PR without evidence; the candidate accepts, the applicable refuses, the result blocks (§12 row 13).
- [ ] Also: whether a ruleset can require the guardrail workflow from the default branch is verified and recorded (§2, R10); `make obs-check` passes (framing §13).

### A3

- [ ] Patterns, versions and parameters live in the design document and configuration, not in ADRs (§11, O-5.2; reading the drafts).

### B1

- [ ] LangSmith import: import check (only `tracing_policy.py` imports `langsmith`) (§11).
- [ ] A0008 traceback leak: sentinel test on exporter, stdout, stderr, stored records, responses (§11).
- [ ] A0006 dependency list: `not_allowed` fixture; import check (§11; §12 row 17).
- [ ] Observability states, reads during an outage: fake collector outage test (§11).
- [ ] Client revocation without outage: reload test (§11).
- [ ] Key format and middleware error body: parser and middleware tests (§11).
- [ ] `with_retry`, `with_fallbacks`, `RetryPolicy`: AST check on a fixture (§11).
- [ ] Simplicity (`CLAUDE.md`): Ruff rules `C901`, `PLR0912` and `PLR0915` enabled in `pyproject.toml` from the first commit, with thresholds stated in the plan.
- [ ] Export-outage test (A0013 invariant 2, state from exports only) (§12 row 8).
- [ ] OpenTelemetry span defaults verified for the pinned version; the sentinel test passes (§12 row 14).
- [ ] Sentinel test over all listed channels and injection points (§12 row 15).
- [ ] Step 2 of the A1 test plan repeated with real code (§12, "Not changed").
- [ ] Also: the `qa` and hook skip is removed (§2 fact 4); versions re-checked before pinning (§2 fact 6).
- [ ] Contract checks in CI: structural validation of `api/openapi.yaml` and of both schemas, resolution of every internal `$ref` (not reported by `openapi-spec-validator` alone), synthetic instances, the contract lint and the positive and negative controls of the A3 proofs (PR review of A3: session `10ef2359`, `REJECTED`; corrections accepted by `d380bc59`, revision 2, and `dbf7c591`, revision 4).

### B2

- [ ] LangSmith: egress contract test (no outbound host other than the fake provider) (§11).
- [ ] `LANGGRAPH_*` refusal; native structured output and `httpx` client injection verified for the pinned `langchain-anthropic` (§11). Stop rule: if either is unsupported, B2 stops and returns to the committee with an ADR amendment (§2).
- [ ] Input bound per allowed model recorded, with its source (§12 row 2).

### B3

- [ ] A0014 downgrade by coverage: property-based test over generated findings and mappings; example tests for each defect (§11).
- [ ] Cost caps: crash, timeout and restart tests on the fake; restore test with open reservations (§11).
- [ ] Failure tests for nodes other than model nodes (§11).
- [ ] Review lifecycle: state-transition tests (§11).
- [ ] Quorum, mandatory experts, partial failures: table-driven tests (§11).
- [ ] Retention: retention task test (§11; §12 row 24).
- [ ] SQLite recovery: backup and restore tests (§11; §12 row 24).
- [ ] A crash at each ledger transition on the fake leaves no billed call `RELEASED` (§12 row 1).
- [ ] Concurrency, lost-notification, failed-commit and saturation tests pass (§12 row 3).
- [ ] Decision-table rows for mapping defects pass (§12 row 6).
- [ ] Decision-table rows for consolidator failure; property and monotonicity tests (§12 row 7).
- [ ] A failure injected in `record` stops admissions and keeps reservations (§12 row 10).

### B4

- [ ] Scanner signal and rule category: response test (§11).
- [ ] Disclosure of private prompts: synthetic disclosure tests with a canary (§11).
- [ ] A canary in an expert output fails that expert before consolidation (§12 row 12).

### B5

- [ ] Cost caps: crash, timeout and restart tests; restore test with open reservations (§11).
- [ ] Idempotency: concurrent submission test (§11).
- [ ] Idempotent cancel, final-state cancel and cancel/complete race tests (§12 row 11).

### C1

- [ ] Retention and restore: restore runbook (§11; §12 row 24).
- [ ] SQLite recovery: runbook (§11).
- [ ] Image digest linked to its commit: runbook record (§11).
- [ ] Alert rules as code and dashboards (§11, deferred).
- [ ] Heartbeat alert rule present (§12 row 8).
- [ ] Backup on a second volume in the namespace: runbook restore record (§12 row 9).

### C3

- [ ] Drift or parity signal (§11, deferred).
- [ ] Also: synthetic injection set run against the real panel and recorded (A0015 invariant 5).
