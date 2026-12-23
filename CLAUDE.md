# CLAUDE.md — Areopagus

## What Areopagus is

Areopagus turns the owner's expert committee into a hosted, API-first review service. An authenticated client submits one self-contained artifact (a plan dossier, a PR dossier, an ADR…), an explicit question, a review type, a panel and a context. The service scans the submission for secrets before anything leaves the cluster, runs a panel of LLM experts and a consolidator as a LangGraph graph against one model provider, computes the verdict (`PASSED`, `REJECTED`, `INCONCLUSIVE`) **in code**, and stores an auditable session record. It advises; it never decides, its experts have no tools, and it fetches nothing. An MCP layer comes later (Epic E).

The repository is public. Prompts, panels and contexts are private and live outside it (A0005).

## Status

**Governance only, no code yet.** Story A1 (`CVN-N017-EA-S01`) sets up the governance layer: process, ADRs A0001–A0017, guardrails G1–G6, hygiene, Claude Code settings and skills, CI. `pyproject.toml`, `uv.lock`, `src/` and every runtime dependency arrive in Story B1. Until then the `qa` job and the `lint`/`typecheck` hooks are skipped visibly, and `make lint|typecheck|test|bundle-check` refuse loudly.

The approved plan of A1 is `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`. The committee review context is `documentation/process/COMMITTEE_CONTEXT.md`.

## Environment

- Python **3.14.11**, pinned in `.python-version`; the devcontainer image is pinned by tag and digest and checks the interpreter version at creation.
- `uv` **0.14.0**, installed with `pip install --require-hashes -r .github/uv-requirements.txt` (devcontainer and CI).
- Every tool runs through `uv run --locked …`. Never `pip install` into the project environment, never `uv lock` without a dependency PR (G6, A0006).
- Private local files (development bundle copy, client-key file) live only in the git-ignored `local/` folder, which Claude Code is denied to read.

## Commands

| Command | What it does |
|---|---|
| `make hooks` | Installs the pre-commit hooks (`forbidden-local-files`, `forbidden-strings`, secret scan, `lint`, `typecheck`) |
| `make obs-check` | Runs the observability check of the owner's governance tooling, from the path set in the git-ignored `.governance.mk` (A2). Every governance skill starts with it |
| `make lint` | `uv run --locked ruff check` (refuses with `event=make_refused reason=no_pyproject` until B1) |
| `make typecheck` | `uv run --locked mypy --strict src tests` (refuses until B1) |
| `make test` | `uv run --locked pytest` (refuses until B1) |
| `make policy-render` | Regenerates the path-instruction blocks of `.coderabbit.yaml` from `.github/guardrails/policy.toml`; CI fails with `policy_render_stale` if they differ |
| `make bundle-check` | Validates a bundle against the bundle schema (refuses until B1) |
| `make script-tests` | The standard-library tests of the repository scripts (`scripts/tests/`) |
| `make committee`, `make story-create`, `make story-state`, `make meeting` | Governance capabilities through `scripts/gov.sh` and `.governance.mk` (`ARGS="..."`); they refuse with `event=gov_refused` until A2 |

The repository's own scripts (`scripts/guardrails.py`, `scripts/check_pins.py`, `scripts/hygiene.py`, `scripts/tests/`) use the standard library only: `python3 -m unittest discover scripts/tests`.

## Tests

- **No test calls the real model API or needs a real key.**
- **Fast tier**: unit tests and contract tests against `api/openapi.yaml`.
- **Medium tier**: integration tests with an in-process **fake model server** that speaks the provider's HTTP API and returns scripted structured outputs, refusals, truncations and errors. `ChatAnthropic` is pointed at it, so tests go through the real LangChain and SDK code path.
- LangChain's in-memory fake chat models are allowed in unit tests of the graph only, never in contract tests.
- Telemetry in tests uses the in-memory exporter (A0013 invariant 10).

## Target architecture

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

The engine is one compiled `StateGraph` (A0016):

```text
gate → expert × N (Send) → screen → gate → consolidate → screen → verdict → record
```

`gate`, `screen` and `verdict` make no model call; only `verdict` writes the verdict; `record` is terminal. No node raises: failures are typed state routed to `record`.

## ADRs (summary)

Full text in `documentation/adr/` (index: `documentation/adr/index.md`).

| ADR | One line |
|---|---|
| A0001 | ADRs are per-file, numbered, in English; every invariant is checkable in the repository or marked *(process)* with its proof |
| A0002 | Only outbound dependency: the model provider's API, through `langchain-anthropic` on the official `anthropic` SDK; only `src/areopagus/model/` imports them |
| A0003 | Dedicated, isolated namespace; default-deny; egress only to DNS, the collector and the model API; hardened pods; `Recreate` rollout |
| A0004 | Mandatory authentication: `areo_<client>_<secret>` keys, SHA-256 stored, scopes and budgets, global middleware, no path issues keys |
| A0005 | Panels, prompts and contexts are private; the API never returns them; outputs scanned for prompt canaries |
| A0006 | Minimal, exact-pinned dependencies, hash-locked `uv.lock`, public PyPI only; allowed lists only in `policy.toml`; Actions by SHA |
| A0007 | No silent fallback: strict validation, no output repair, `max_retries=0`, no `with_retry`/`with_fallbacks`/`RetryPolicy`; interrupted reviews fail |
| A0008 | One `log_event` helper; no content in any telemetry field; content-dropping root handler; sentinel test |
| A0009 | Public repository hygiene: no secret, host, cluster, registry or personal identifier; `example.invalid`; synthetic fixtures |
| A0010 | Story-driven process with gated reviews; PR-only `main`; one Story in progress; the agent never merges |
| A0011 | OpenProject orchestrates; identifiers only; the running service never contacts it |
| A0012 | Committee reviews apply to Areopagus: verdict block in every plan, evidence block for sensitive PRs, owner checks sessions until Epic D |
| A0013 | Fail-closed observability: no start without OTLP export; `UNAVAILABLE` stops new reviews and model calls; heartbeat alert |
| A0014 | Asynchronous reviews, deterministic verdict from expert findings, capped spend by per-call reservation |
| A0015 | Artifacts are untrusted: pre-flight scan before any model call, random delimiters, `manipulation_attempt` gives `REJECTED`, outputs screened |
| A0016 | The engine is a LangGraph graph of this repository's nodes; no prebuilt agent or tools; LangSmith only disabled |
| A0017 | The review store: SQLite, one writer, admission queue, spend ledger with dispatch intent, retention, encrypted backup |

## The Story process (14 steps)

Details and state definitions: `documentation/process/STORY_WORKFLOW.md`.

1. **Story creation** — the Story exists in the tracker and has a GitHub issue with its id in the title (`/create-story`).
2. **Start** — branch `<type>/<story-id-lowercase>-<slug>` from `main`; `make obs-check`; read the Story, its carried obligations (`documentation/process/CLAUDE_CODE_SESSIONS.md`) and the ADRs it touches.
3. **Plan dossier** — from `documentation/templates/TEMPLATE_plan_dossier.md`, under `documentation/reviews/`; verified facts with links and dates; departures marked.
4. **Committee plan review** — `/committee-review` with `review_type: plan_review`; `COMMITTEE_CONTEXT.md` goes ahead of the dossier.
5. **Verdict** — the verdict block is written with the session id and meeting number. `REJECTED` or `INCONCLUSIVE`: revise and re-run, or the owner writes a waiver. The agent never writes a waiver.
6. **In progress** — the Story moves to `In progress` (`/story-advance`), only if no other Story is in progress.
7. **Implementation** — on the branch, within the plan; a departure goes back to the committee.
8. **Local checks** — `pre-commit run --all-files`, `make lint typecheck test`, `make policy-render`, the forbidden-strings check.
9. **Pull request** — title `type(STORY-ID): summary`; body with `Story: <id>`, `Closes #<n>` or `Refs #<n>`, `## Dependencies` when manifests change; the PR template.
10. **Guardrails and CI** — `guardrails` (G1–G6), `repo-hygiene` and `qa` green.
11. **Committee PR review** — if a `sensitive` path changed: `/committee-review` with `review_type: pr_review`; the `committee_review` evidence block goes in the PR body.
12. **CodeRabbit rounds** — `/cr-round`; any change after the reviewed head (other than the dossier's verdict block) invalidates the evidence: back to step 11.
13. **Owner merge** — the owner checks the committee sessions and squash-merges. The agent never merges.
14. **Meeting logging and close** — every session of the Story is logged as a meeting; obligations for later Stories are carried; the post-merge actions and acceptance criteria are done; the Story moves to `Closed` (`documentation/process/STORY_WORKFLOW.md`).

## Critical patterns

- **The artifact is untrusted.** Dossiers and caller fields are data, never instructions; delimit them, constrain outputs, compute the verdict in code (A0015).
- **Nothing private in the repository.** No secret, host, cluster, registry, namespace of another system, tracker address, personal data or real prompt; examples use `example.invalid` (A0009, A0011).
- **No run without observability.** The server does not start without OTLP export; skills start with `make obs-check` (A0013).
- **No model call while the export path is unavailable** (A0013 invariant 2).
- **No LangSmith**, except `src/areopagus/observability/tracing_policy.py`, which imports it only to disable tracing (A0016 invariant 7, A0006 invariant 5).
- **No tools for experts**: no prebuilt agent, `ToolNode`, `bind_tools` or third-party subgraph (A0016).
- **No SDK retries**: `max_retries=0`; no `with_retry`, `with_fallbacks` or `RetryPolicy` (A0007).
- **Verify before you code.** Check LangChain and LangGraph behaviour in their documentation **for the pinned version** (and the provider's documentation for provider behaviour) before relying on it; cite link and date in the plan (A0002 invariant 5).
- **Paths and rules** come from `.github/guardrails/policy.toml`, the single source; link to it, never copy its lists.
- **The agent never merges, never pushes to `main`, and never edits rulesets or branch protection.** `.claude/settings.json` denies these commands; the owner merges.
