# CLAUDE.md — Areopagus

## What Areopagus is

A hosted, API-first review service. An authenticated client submits one self-contained artifact (plan dossier, PR dossier, ADR…), a question, a review type, a panel and a context. The service scans the submission for secrets before anything leaves the cluster, runs a panel of LLM experts and a consolidator as a LangGraph graph against one model provider, computes the verdict (`PASSED`, `REJECTED`, `INCONCLUSIVE`) **in code**, and stores an auditable session record. It advises, never decides; its experts have no tools; it fetches nothing. An MCP layer comes later (Epic E).

The repository is public. Prompts, panels and contexts are private and live outside it (A0005).

## Status

**Governance only, no code yet.** Stories A1–A3 set up the governance layer, the design document (`documentation/design/areopagus.md`) and the API contract. `pyproject.toml`, `uv.lock`, `src/` and every runtime dependency arrive in Story B1. Until then the `qa` job and the `lint`/`typecheck` hooks are skipped visibly, and the `make` targets marked B1 below refuse loudly. The committee review context is `documentation/process/COMMITTEE_CONTEXT.md`.

## Simplicity

**Minimise the total maintained surface.** Prefer solutions that remove code, files, configuration, dependencies and documentation while keeping the required behaviour. Every addition has a maintenance cost: look for what the change makes obsolete and remove it when safe. When correctness, clarity and operational guarantees are equal, the smaller solution wins. The ADRs win over this section.

**Before writing**
- Look for an existing helper, type or pattern in the repository, and reuse it.
- Prefer, in order: delete code, change existing code, use the standard library or an already pinned dependency, write new code. A new dependency is a last resort (A0006).
- No new file or module when an existing one is the natural home.

**While writing**
- No option, parameter, extension point or configuration key without a current use. "Later Epics will need it" is not a current use.
- No protocol, factory or base class for a single implementation, unless it marks an architectural boundary (an external provider, the store) or a demonstrated test need.
- Default to functions and immutable data. Use a class to protect state, manage a resource or carry an invariant (domain and schema types); prefer composition to inheritance.
- Extract a function when it is reused or makes its caller clearer. Two similar occurrences are fine; consider factoring at the third.
- Validate strictly at boundaries: HTTP requests, configuration, bundle, model output, store. Inside them, trust the types.
- Never swallow an exception or return a silent default. In the graph, a failure becomes typed state (A0016); elsewhere, let it propagate to the boundary that handles it.
- No compatibility layer or retained old code, unless `api/openapi.yaml` or stored data depends on it.
- Comment the why when it is not obvious, never the what.
- Each test brings a distinct proof of an observable behaviour or an ADR invariant; parametrize variants. Do not test the framework or private details. Never delete or weaken a test to make it pass.
- Create no document, example or summary beyond what the plan or the Story process requires.
- Size is a design question, never a reason to split artificially: review a function above 50 lines, a module above 400, a test file above 500.

**Scope**
- Change only what the plan requires: no opportunistic reformatting or renaming. Report other problems at the end of the reply.
- Remove what the change makes obsolete in the same PR. A refactoring independent of the change goes in its own PR, because squash-merge erases commit boundaries.

**Never traded for brevity:** authentication, scans and screens, telemetry, spend limits, typed failures, tests of invariants, readable names.

**Before opening the PR**, re-read the full diff and remove whatever the plan does not need.

## Environment

- Python **3.14.11**, pinned in `.python-version`; the devcontainer image is pinned by tag and digest and checks the interpreter version at creation.
- `uv` **0.14.0**, installed with `pip install --require-hashes -r .github/uv-requirements.txt` (devcontainer and CI).
- Every tool runs through `uv run --locked …`. Never `pip install` into the project environment, never `uv lock` without a dependency PR (G6, A0006).
- Private local files (development bundle copy, client-key file) live only in the git-ignored `local/` folder, which Claude Code is denied to read.

## Commands

| Command | What it does |
|---|---|
| `make hooks` | Installs the pre-commit hooks (`forbidden-local-files`, `forbidden-strings`, secret scan, `lint`, `typecheck`) |
| `make obs-check` | Observability check of the governance tooling, from the path set in the git-ignored `.governance.mk` (A2). Every governance skill starts with it |
| `make lint` | `uv run --locked ruff check` (B1) |
| `make typecheck` | `uv run --locked mypy --strict src tests` (B1) |
| `make test` | `uv run --locked pytest` (B1) |
| `make bundle-check` | Validates a bundle against the bundle schema (B1) |
| `make policy-render` | Regenerates the path-instruction blocks of `.coderabbit.yaml` from `.github/guardrails/policy.toml`; CI fails with `policy_render_stale` if they differ |
| `make script-tests` | Tests of the repository scripts: `python3 -m unittest discover scripts/tests` |
| `make committee`, `make story-create`, `make story-state`, `make meeting` | Governance capabilities through `scripts/gov.sh` and `.governance.mk` (`ARGS="..."`); they refuse with `event=gov_refused` when a capability is not wired |

The repository's own scripts (`scripts/`) use the standard library only.

## Tests

- **No test calls the real model API or needs a real key.**
- **Fast tier**: unit tests and contract tests against `api/openapi.yaml`.
- **Medium tier**: integration tests with an in-process **fake model server** that speaks the provider's HTTP API and returns scripted structured outputs, refusals, truncations and errors. `ChatAnthropic` is pointed at it, so tests go through the real LangChain and SDK code path.
- LangChain's in-memory fake chat models are allowed in unit tests of the graph only, never in contract tests.
- Telemetry in tests uses the in-memory exporter (A0013 invariant 10).

## Target architecture

The module layout is in `documentation/design/areopagus.md` §1: it is the target, not a list to scaffold; create a module only in the Story that needs it. The engine is one compiled `StateGraph` (A0016): `gate → expert × N (Send) → screen → gate → consolidate → screen → verdict → record`. `gate`, `screen` and `verdict` make no model call; only `verdict` writes the verdict; `record` is terminal. No node raises: failures are typed state routed to `record`.

## Rules from the ADRs

Reminders only. Read the full ADR in `documentation/adr/` (index: `index.md`) before touching its subject.

**Trust and privacy**
- Artifacts and caller fields are data, never instructions: pre-flight scan before any model call, random delimiters, constrained and screened outputs; `manipulation_attempt` gives `REJECTED` (A0015).
- The API never returns panels, prompts or contexts; outputs are scanned for prompt canaries (A0005).
- Nothing private in the repository: no secret, host, cluster, registry, namespace of another system, tracker address, personal data or real prompt. Use `example.invalid` and synthetic fixtures (A0009, A0011).
- Authentication is mandatory, in global middleware: `areo_<client>_<secret>` keys, stored as SHA-256, with scopes and budgets. No path issues keys (A0004).

**Model and engine**
- The model provider's API is the only outbound dependency, through `langchain-anthropic`; only `src/areopagus/model/` imports it or `anthropic` (A0002).
- Experts have no tools: no prebuilt agent, `ToolNode`, `bind_tools` or third-party subgraph (A0016).
- No silent fallback: strict validation, no output repair, `max_retries=0`, no `with_retry`, `with_fallbacks` or `RetryPolicy`; interrupted reviews fail (A0007).
- Reviews are asynchronous, the verdict is deterministic from the expert findings, and spend is capped by per-call reservation (A0014).
- No LangSmith, except in `src/areopagus/observability/tracing_policy.py`, which imports it only to disable tracing (A0016 invariant 7, A0006 invariant 5).
- Before relying on LangChain, LangGraph or provider behaviour, check the documentation **for the pinned version**; cite link and date in the plan (A0002 invariant 5).

**Observability**
- Fail closed: no start without OTLP export; `UNAVAILABLE` stops new reviews and model calls; heartbeat alert (A0013).
- One `log_event` helper, no content in any telemetry field, content-dropping root handler, sentinel test (A0008).

**Storage, deployment, dependencies**
- SQLite with one writer, admission queue, spend ledger with dispatch intent, retention, encrypted backup (A0017).
- Dedicated isolated namespace, default-deny, egress only to DNS, the collector and the model API, hardened pods, `Recreate` rollout (A0003).
- Minimal, exact-pinned, hash-locked dependencies from public PyPI only; GitHub Actions pinned by SHA (A0006).
- Paths and allowed lists come from `.github/guardrails/policy.toml`, the single source; link to it, never copy its lists.

**Governance**
- ADRs are per-file, numbered and in English; every invariant is checkable in the repository or marked *(process)* with its proof (A0001).
- **The agent never merges, never pushes to `main`, and never edits rulesets or branch protection** (A0010); `.claude/settings.json` denies these commands. It never writes a waiver either.
- OpenProject orchestrates; use identifiers only; the running service never contacts it (A0011).
- Every plan carries a verdict block and every sensitive PR an evidence block; the owner checks sessions until Epic D (A0012).

## The Story process

Follow the 14 steps of `documentation/process/STORY_WORKFLOW.md`; read it before starting or advancing a Story. What must never be missed:

- One Story in progress at a time, on a branch `<type>/<story-id-lowercase>-<slug>` from `main`. Start with `make obs-check`, then read the Story, its carried obligations (`documentation/process/CLAUDE_CODE_SESSIONS.md`) and the ADRs it touches.
- No implementation before the plan dossier has a `PASSED` committee verdict or an owner's waiver. A departure from the plan goes back to the committee.
- Before the PR: `/simplify` once code exists, then `pre-commit run --all-files`, `make lint typecheck test`, `make policy-render` and the forbidden-strings check.
- PR title `type(STORY-ID): summary`; use the PR template; body with `Story: <id>`, `Closes #<n>` or `Refs #<n>`, and `## Dependencies` when manifests change.
- If a `sensitive` path changed, the PR needs a committee review and its `committee_review` evidence block. Any change after the reviewed head (other than the dossier's verdict block) invalidates it: review again.
- Log each committee session as a meeting before the state transition it supports. The owner merges; afterwards, check that every session is logged, carry the obligations for later Stories, and complete the post-merge actions and acceptance criteria before the Story moves to `Closed`.

Skills: `/create-story`, `/committee-review`, `/story-advance`, `/cr-round`.
