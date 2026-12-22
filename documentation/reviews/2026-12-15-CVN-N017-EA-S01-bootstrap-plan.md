# Plan — `CVN-N017-EA-S01` — Governance layer of the Areopagus repository

**Story**: `CVN-N017-EA-S01` (Epic A — Foundation, Story A1) · **wp**: `wp#287` · **Issue**: #3 · **Date**: 2026-12-15 · **Revision**: 6 (2026-12-22)

> `wp#<n>` is filled when the owner has created the work package. Every point where this plan departs from the Areopagus framing dossier (revision 2) is marked **[DEPARTURE Dn]** and listed in §10.
>
> **History.** Revision 2: Python, LangGraph and the LangChain stack (owner decision). Revision 3: no reference to any other repository (owner decision). Revision 4: answers committee sessions `117a6558` and `7dffd0d1`.
>
> **Revision 5** answered committee sessions `4848fc44`, `f7b84400`, `5ba7b2d5`, `9bec0396` and the owner's first review (§11).
>
> **Revision 6 (2026-12-22)** is a targeted corrective revision. It answers committee sessions `aac6a6dc`, `4fabfe17`, `363df82b`, `a69dc1ba` and the owner's second review, without reopening accepted decisions; each correction is in §12 with its acceptance criterion and Story. The three central guarantees, stated with their conditions:
> - **Verdict integrity.** If any successful expert reports a blocker or a `manipulation_attempt`, the review is never `PASSED`. The consolidator can lower such a blocker to `INCONCLUSIVE` only by dismissing it explicitly with a reason, which is recorded; if the consolidator fails, the experts' blockers still give `REJECTED` (A0014). Residual: an expert manipulated into silence.
> - **Spend.** Recorded spend, held and settled, never exceeds a cap, provided the per-call worst case is a true upper bound of billable usage. That bound is a B2 exit criterion; until it is established for a model, the cap is a conservative estimate, not an absolute guarantee (A0014, A0017).
> - **Review before merge.** CI refuses a sensitive change without an evidence block bound to the reviewed commits and dossier; that the session exists is checked by the owner until Epic D, and a PR can still edit the workflow file that judges it until a ruleset can pin it (§3.3, R10, R11).

## 1. Goal and scope

**Context (for a reader without the repository).** The owner runs an "expert committee": a private script that sends a self-contained Markdown dossier to several LLM "expert" perspectives and a consolidator, and returns a verdict, an 8-hex session id, blockers and a cost. **Areopagus** turns it into a hosted, API-first review service on the owner's Kubernetes cluster: authenticated clients submit a dossier and a question, the service checks the dossier for secrets before anything leaves the cluster, runs the panel as a LangGraph graph against one model provider's API (through `langchain-anthropic`, on the provider's official SDK), computes the verdict deterministically in code, and stores an auditable record. An MCP layer comes later. The service spends money on every call and holds a paid API key, so it has the owner's full governance.

**This Story** sets up the governance layer of the public `areopagus` repository: process, ADRs, guardrails, hygiene, Claude Code settings and skills, CI. It delivers **no application code, no runtime dependency and no infrastructure**.

**In scope.**
- Write the governance files listed in §3.2.
- Write ADRs A0001–A0017 (drafts in Appendix A) and their index.
- Write the guardrail policy (`.github/guardrails/policy.toml`), its evaluator and its tests, and the PR guardrails G1–G6 (§3.3).
- Write the CI `qa` job, the dependency-pin check and the pre-commit `lint` and `typecheck` hooks for Python, skipped visibly while the repository has neither `pyproject.toml` nor `src/` **[DEPARTURE D9]**.
- Pin the Python version and the devcontainer image (§2).
- Move the framing dossier to `documentation/reviews/2026-12-13-CVN-N017-EA-S01-framing.md`.

**Exit.** CI green on a repository with no `pyproject.toml`; every guardrail and every pin-check rule proven by an independent negative and a positive control (§7); ADR index complete; guardrails **reporting** on the PR. Enforcement (required checks, applicable policy from the base branch) starts in A2 (§3.3, R8).

**Out of scope.**
- `pyproject.toml`, `uv.lock`, the `ruff`, `mypy` and `pytest` configuration, and every runtime dependency: they arrive in B1 (Q1, decided).
- GitHub settings and rulesets, CodeRabbit installation, `.governance.mk`, the OpenProject project (Story A2). `.forbidden-strings` is private and git-ignored; the owner has already created it in the working tree, so A1's pre-commit run uses it.
- The design document, `api/openapi.yaml` and the bundle schema (Story A3).
- Automatic verification of committee sessions (Epic D).
- Any change to another repository.

**Self-containment.** This dossier and `COMMITTEE_CONTEXT.md` refer to no content of another repository. The *process* still depends on the owner's private governance tooling until Epic D (§5).

## 2. Verified facts

**Confirmed (checked on 2026-12-22):**

1. **Python release line.** From python.org's release API (<https://www.python.org/api/v2/downloads/release/>) and the status page (<https://devguide.python.org/versions/>):
   - **3.14.11** was released on 2026-12-08. The 3.14 line is in bugfix, and its end of life is 2030-10.
   - **3.15.3** was released the same day. 3.15.0 came out in October 2026, and the line's end of life is 2031-10.
   - 3.16 is the development branch, with release planned for 2027-10.
   - **Proposal: `.python-version` = `3.14.11`** (Q3). The 3.14 line has had a year of wheels and fixes. Its end of life is four years away.
2. **Python standard library.** `sqlite3` is a stable standard-library module, so the Node concern of revision 1 (`node:sqlite` still a release candidate) disappears for Story B3. Python has no production HTTP server in its standard library, so an ASGI framework and server become a runtime dependency. The owner chose FastAPI on uvicorn (framing Q14, with the conditions of framing §4.1). On 2026-12-22, PyPI lists `fastapi` 0.168.4, which depends on `starlette`, `pydantic`, `anyio`, `typing-extensions`, `typing-inspection`, `annotated-doc` and `opentelemetry-api`, and `uvicorn` 0.58.0, which depends on `click` and `h11`. They are pinned in B1.
3. **Devcontainer image.** The Microsoft devcontainer registry (<https://mcr.microsoft.com/v2/devcontainers/python/tags/list>) lists the tag `mcr.microsoft.com/devcontainers/python:3.3.4-3.14-trixie` (latest 3.3.x for Python 3.14). Its index digest is `sha256:80dc8003934b4b734ae187a979a357a1985bf95e2ea2ec23ae39006679e5882f`. The digest fixes the interpreter; the `postCreateCommand` fails if `python --version` differs from `.python-version`, so a mismatch cannot go unnoticed.
4. **CI and hooks without a `pyproject.toml`.** The `qa` job and the pre-commit `lint` and `typecheck` hooks skip only while the tree has **neither** `pyproject.toml` **nor** `src/`, with a visible `::notice::` and a job-summary line. If `src/` exists without `pyproject.toml`, `repo-hygiene` fails with `code_without_pyproject`. B1 removes the skip (B1 exit criterion).
5. **`.secrets.baseline`** is generated for this repository's tree with detect-secrets v1.5.0.
6. **LangGraph and LangChain packages.** From the PyPI JSON API (`https://pypi.org/pypi/<package>/json`), latest versions on 2026-12-22:

   | Package | Version | Released | Requires Python | Notes |
   |---|---|---|---|---|
   | `langgraph` | 1.3.6 | 2026-12-22 | ≥ 3.11 | depends on `langchain-core` < 2, `langgraph-checkpoint` < 5, `langgraph-prebuilt` < 1.3, `langgraph-sdk` < 0.5, `pydantic`, `xxhash` |
   | `langchain-core` | 1.9.6 | 2026-12-21 | ≥ 3.11, < 4 | **depends on `langsmith` (≥ 0.16.12, < 1.0.0)**, `httpx`, `tenacity`, `pyyaml`, `pydantic` |
   | `langchain-anthropic` | 1.9.3 | 2026-12-22 | ≥ 3.11, < 4 | depends on `anthropic` ≥ 0.120.0 and `langchain-core` ≥ 1.9.4, < 2 |
   | `anthropic` (official SDK) | 2.25.0 | 2026-12-22 | ≥ 3.10 | |
   | `langsmith` | 0.18.2 | 2026-12-21 | ≥ 3.11 | |
   | `langgraph-checkpoint-sqlite` | 3.2.0 | 2026-12-10 | ≥ 3.11 | only if framing Q13 changes |
   | `opentelemetry-api`, `-sdk`, `-exporter-otlp-proto-http` | 1.46.2 | 2026-12-17 | ≥ 3.10 | |
   | `uv` | 0.14.0 | 2026-12-17 | | the environment and lockfile tool |

   - `langchain-core` lists Python 3.11 to 3.15 in its classifiers.
   - The compiled transitive dependencies (`pydantic-core` 2.50.5, `xxhash` 4.1.0, `uuid-utils` 1.3.0) publish wheels for CPython 3.14 and 3.15.
   - **A1 pins none of these** (no `pyproject.toml`). They are recorded so that B1 starts from known facts. Three of them were released the day of this check, and B1 re-checks them before pinning.
7. **LangSmith tracing.** LangSmith's documentation (<https://docs.langchain.com/langsmith/trace-with-langchain>, <https://docs.langchain.com/langsmith/conditional-tracing>) says that standalone code is traced only when `LANGSMITH_TRACING=true` is set. Precedence: `tracing_context(enabled=…)` first, then `ls.configure(enabled=…)`, then environment variables. Tracing is **on by default** only inside LangSmith Deployment's Agent Server, which Areopagus does not use. The A0016 invariants build on this (Appendix A).
8. **Pinned Actions and pre-commit hooks.** Latest releases from the GitHub releases API (`https://api.github.com/repos/<owner>/<repo>/releases/latest`); tag commits from `git ls-remote https://github.com/<owner>/<repo> refs/tags/<tag>^{}`:
   - `actions/checkout` v7.0.1 (2026-07-20), commit `3d3c42e5aac5ba805825da76410c181273ba90b1`;
   - `actions/setup-python` v7.1.0 (2026-10-22), commit `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`;
   - `pre-commit/pre-commit-hooks` v6.0.0 (2025-08-09), commit `3e8a8703264a2f4a69428a0aa4dcb512790b2c8c`;
   - `Yelp/detect-secrets` v1.5.0 (2024-05-06), commit `01886c8a910c64595c47f186ca1ffc0b77fa5458`.
   `astral-sh/setup-uv` is no longer used: CI installs `uv` like the devcontainer (fact 9), so one hash-verified mechanism serves both. Pre-commit `rev:` fields are these commit SHAs, with the tag in a comment.
9. **`uv` 0.14.0 wheels** on PyPI (<https://pypi.org/pypi/uv/0.14.0/json>), installed with `pip install --require-hashes -r .github/uv-requirements.txt` in CI and in the devcontainer:
   - `manylinux2014_x86_64`: `sha256:db600d1278ae358b79cad74f956e1e147a9d234303dbf67c2749bb9f0446bb66`;
   - `manylinux_2_28_aarch64`: `sha256:48006965143d897c13ea391911db5611305bddbfb87cd3703ee5ffe72515a471`.
10. **GitHub pull-request events and approvals** (<https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows>, <https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/reviewing-proposed-changes-in-a-pull-request>):
   - `pull_request` runs by default only on `opened`, `synchronize` and `reopened`; a body or label change re-runs a workflow only if `edited`, `labeled` and `unlabeled` are listed;
   - with `pull_request`, the workflow definition is taken from the PR's merge commit, so a PR can change the workflow that checks it;
   - the author of a pull request cannot approve it.

**Assumed (not re-verified today):**
- Areopagus's A2 applies `GITHUB_SETUP.md`, which asks for `guardrails`, `repo-hygiene` and `qa` as required checks on `main`.

**Could not verify** (each has an owner Story and a stop rule):
- That nothing in `langgraph`, `langchain-core` or `langchain-anthropic` contacts a host other than the model API when LangSmith tracing is off (framing H11). B2 proves it with the egress contract test, C2 with the cluster isolation test.
- How `with_structured_output` of the pinned `langchain-anthropic` produces structured output (native parameter or forced tool call), and whether `ChatAnthropic` accepts an injected `httpx` client or transport (A0002, A0003 invariant 3). The provider's current Opus and Sonnet models reject a forced `tool_choice`. **Stop rule:** if B2 finds either unsupported for the pinned version, B2 stops and returns to the committee with an ADR amendment; it does not work around it.
- Whether a GitHub repository ruleset on this repository can require the guardrail workflow from the default branch, which would remove residual R10 (verified in A2).

## 3. Approach

### 3.1 Order of work on the branch `chore/cvn-n017-ea-s01-bootstrap`

1. `git init` is done (the folder is a standalone repository; nothing is committed).
2. Write the files of §3.2, with the rules of §3.3–§3.4.
3. Write ADRs A0001–A0017 and `documentation/adr/index.md` from Appendix A.
4. Generate `.secrets.baseline` (detect-secrets v1.5.0); run `pre-commit run --all-files`.
5. First push: an initial commit on `main` is unavoidable for an empty GitHub repository. It contains only `README.md` and `LICENSE`, made by the owner. Everything else arrives through the PR of this Story, so the guardrails run on it **[DEPARTURE D5]**.

### 3.2 File list

| File | Content |
|---|---|
| `.claude/settings.json` | Deny list: `Read(./local/**)`, `Read(/local/**)`, and `Bash` rules for commands naming `local/` (§3.4) **[DEPARTURE D3]**; `Bash` rules for `gh pr merge`, `git push` to `main` and `gh api` on rulesets and branch protection (§3.3). `Bash` rules match command text only (R9) |
| `.claude/hooks/save-plan.sh` | Saves the plan of a session as a dossier |
| `.claude/skills/committee-review/SKILL.md` | The committee-review skill; it writes the evidence block of §3.3. An "Areopagus mode" comes in Epic D |
| `.claude/skills/create-story/SKILL.md`, `story-advance/`, `cr-round/` | Story creation, state changes, CodeRabbit rounds |
| `.coderabbit.yaml` | Path instructions generated from `policy.toml` categories (`make policy-render` writes the block; `repo-hygiene` fails with `policy_render_stale` if it differs), plus `documentation/adr/`. The instruction for `src/areopagus/engine/` and `model/` checks the A0016 rules. Allowed hosts: public documentation sites, `example.invalid` |
| `.devcontainer/devcontainer.json` | Image by tag and digest (fact 3); `postCreateCommand` installs `uv` from `.github/uv-requirements.txt` with `--require-hashes`, then checks the Python version. VS Code extensions for Python and Ruff |
| `.editorconfig`, `.vscode/extensions.json` | Editor defaults; Python, Ruff and Mypy extensions |
| `.env.example` | Fake values only: `MODEL_API_KEY_FILE`, `CLIENTS_FILE`, `BUNDLE_DIR`, `FORBIDDEN_STRINGS_FILE`, `DATABASE_PATH`, `PUBLIC_BASE_URL=https://example.invalid`, `PORT`, `LOG_LEVEL`, `OTEL_SERVICE_NAME`, `OTEL_EXPORTER_OTLP_ENDPOINT`. No `OTEL_*_HEADERS`. A comment states A0016 invariant 7: the server refuses to start if a variable starting with `LANGSMITH_`, `LANGCHAIN_`, `LANGGRAPH_` or `ANTHROPIC_` is set |
| `.github/guardrails/policy.toml` | **The single declarative source** of the guardrails: policy version, path categories with their patterns (`code`, `sensitive`), rules G1–G6, label exemptions (G1–G2 only), the evidence-block schema, and the allowed direct dependencies of A0006 |
| `scripts/guardrails.py` | The evaluator: reads `policy.toml` and the PR's metadata and changed paths (added, modified, renamed old and new, deleted), and prints one result per rule. Standard library only (`tomllib`, `re`, `subprocess` for `git`) |
| `scripts/check_pins.py` | The pin check of `repo-hygiene`, standard library only; its allowed-dependency list is read from `policy.toml` |
| `scripts/tests/` | `unittest` suites for both scripts, run by `repo-hygiene` with the system Python, no dependency: `test_patterns.py` (the case table of §3.3), `test_rules.py` (one negative and one positive per rule G1–G6 and per evidence-block defect), `test_pins.py` with committed fixture projects under `scripts/tests/fixtures/` (one per pin-check rule, plus a valid one) |
| `.github/uv-requirements.txt` | `uv==0.14.0` with the hashes of fact 9 |
| `.github/hygiene-requirements.txt` | `detect-secrets==1.5.0` and its dependencies, with hashes, for `repo-hygiene` |
| `.github/PULL_REQUEST_TEMPLATE.md` | The evidence block of §3.3; "No test calls the real model API or needs a real key"; a link to `policy.toml` instead of a copy of the paths |
| `.github/workflows/ci.yml` | `repo-hygiene` and `qa`, detailed below **[DEPARTURE D9]** |
| `.github/workflows/pr-workflow-guardrails.yml` | Runs `scripts/guardrails.py`. Trigger `pull_request` with `types: [opened, synchronize, reopened, edited, labeled, unlabeled, ready_for_review]` (fact 10), never `pull_request_target`; `permissions: contents: read, pull-requests: read`; title and body through `env:`; `fetch-depth: 0` for the evidence check. From A2 it evaluates the **applicable** policy (from the base branch) and the **candidate** policy (§3.3) |
| `.gitignore` | `local/`, `.claude/settings.local.json`, `*.sqlite`, `*.db`, `.venv/`, `__pycache__/`, tool caches |
| `.pre-commit-config.yaml` | `rev:` by commit SHA (fact 8). `forbidden-local-files` blocks `local/` and `clients*.y*ml` at any depth. `forbidden-strings` fails closed when `.forbidden-strings` is absent. `lint` and `typecheck` run `uv run --locked ruff check` and `uv run --locked mypy`, with the skip semantics of fact 4 |
| `.secrets.baseline` | Generated for this tree (fact 5) |
| `CLAUDE.md` | What Areopagus is, environment, commands, test tiers, architecture, ADR summary A0001–A0017, the 14-step process, critical patterns. Refers to `policy.toml` for paths instead of listing them |
| `Makefile` | `OP_PROJECT ?= areopagus`; `obs-check` runs the governance tooling's script from the path set in the git-ignored `.governance.mk` (A2); `lint`, `typecheck`, `test` call `uv run --locked` and refuse loudly (`event=make_refused reason=no_pyproject`) until B1; `policy-render`; `bundle-check` (refuses until B1); the governance targets |
| `scripts/gov.sh`, `scripts/check_forbidden_strings.sh` | Governance helper; the forbidden-strings check |
| `documentation/adr/*` | A0001–A0017 + index (Appendix A) |
| `documentation/templates/*` (5 files) | Dossier (with the verdict, waiver and evidence blocks), ADR and Story templates |
| `documentation/process/STORY_WORKFLOW.md`, `GITHUB_SETUP.md`, `SKILL_AUTHORING_STANDARD.md` | The process; the GitHub settings of A2 (required checks, ruleset, identity model of §3.3, break-glass); the skill standard |
| `documentation/process/GOVERNANCE_TOOLING.md` | Tracker project `areopagus`; what the governance tooling must provide; interim Story creation |
| `documentation/process/CLAUDE_CODE_SESSIONS.md` | Prompts for A2, A3 and B1, and the **carried obligations**: for each later Story (A2–C3), the acceptance criteria assigned to it in §11 and §12, to be copied into the Story when it is created, so that no planned verification is lost |
| `documentation/process/COMMITTEE_CONTEXT.md` | The committee review context (Q5), version 6, citing this revision **[DEPARTURE D10]** |
| `documentation/runbooks/.gitkeep` | The cluster runbook arrives with C1 **[DEPARTURE D2]** |
| `documentation/reviews/`, `stories/`, `epics/` | `.gitkeep`; framing dossier moved into `reviews/` |
| `observability/README.md`, `observability/dashboards/.gitkeep`, `observability/dev/.gitkeep` | Event table, golden fields, "never in telemetry" list |
| `SECURITY.md` | Threat table; residual risks accepted in the ADRs and in §6; "before the first real deployment" checklist |
| `README.md`, `LICENSE` (MIT), `CHANGELOG.md` | Status "governance only, no code yet" |
| `.python-version` | `3.14.11` |

**`ci.yml` in detail.**

**`repo-hygiene`** runs the repository's scripts with the system Python and the standard library. Two tools are installed first, each with `pip install --require-hashes`: `uv` from `.github/uv-requirements.txt` (for `lock_stale`) and `detect-secrets` 1.5.0 with its dependencies from `.github/hygiene-requirements.txt`, whose hashes are generated with `uv pip compile --generate-hashes` at implementation and recorded in the PR. Each check fails with its own rule id:
- `actions_unpinned`: every third-party `uses:` is a 40-hex SHA;
- `publish_permission`: no `packages: write`, `id-token: write` or push step;
- `adr_index`: the set of `documentation/adr/A[0-9]*.md` equals the set listed in `index.md` (additions, renames and deletions);
- `script_tests`: `python -m unittest discover scripts/tests` passes (pattern table, rule negatives, pin fixtures);
- `policy_render_stale`: the rendered blocks of `.coderabbit.yaml` match `policy.toml`;
- `secrets_scan`: detect-secrets against the baseline, so `--no-verify` does not bypass it;
- `private_files`: no `local/`, `clients*.y*ml`, `.env` or database file is tracked;
- `code_without_pyproject`: `src/` exists without `pyproject.toml`;
- the **pin check**, when `pyproject.toml` exists: `no_lock`; `lock_stale` (`uv lock --check`); `unpinned` (any requirement in `[project] dependencies`, `optional-dependencies`, `[dependency-groups]` or `[build-system] requires` not `==`); `non_registry_source` (a git, URL or path source in `[tool.uv.sources]`; any `[[tool.uv.index]]`, `index-url` or `extra-index-url`; or a lock entry whose source is not the public PyPI registry, **except the root project itself**: the entry whose name is `[project] name` with source `editable = "."` or `virtual = "."`. Any other local, editable, workspace, git or URL entry fails); `not_allowed` (a direct runtime dependency missing from `policy.toml`).

**`qa`**: `actions/setup-python` by SHA, `uv` from `.github/uv-requirements.txt` with hashes, then `uv sync --locked` (step id `sync`) and four steps, each with `if: ${{ !cancelled() && steps.sync.outcome == 'success' }}`, so every step reports when the environment is ready and none runs when it is not: `uv run --locked ruff check`, `uv run --locked ruff format --check`, `uv run --locked mypy --strict src tests`, `uv run --locked pytest`. Skipped visibly only while neither `pyproject.toml` nor `src/` exists (fact 4).

### 3.3 Guardrails

The guardrails are defined in full here and in `policy.toml`; this repository depends on no other definition **[DEPARTURE D11]**. The ADRs state the principles (A0010, A0012); `policy.toml` holds the patterns and rules; documents link to it rather than copy it.

| Guard | Rule (negative test in `scripts/tests/test_rules.py`) |
|---|---|
| G1 | The PR title is `type(STORY-ID): summary`. Labels `docs`, `chore`, `trivial` allow a title without a Story id |
| G2 | Unless exempted by those labels, the body has `Story: <id>` equal to the title's id, and `Closes #<n>` or `Refs #<n>` |
| G3 | A PR that changes a `code` path references a plan dossier under `documentation/reviews/` whose Story id equals the PR's, and whose verdict line is `PASSED`, or `REJECTED`/`INCONCLUSIVE` with a complete waiver line. The dossier's verdict block must already exist on the base branch, or be the only change of the PR to that dossier after the reviewed commit (below) |
| G4 | A PR that adds, changes, renames or deletes `documentation/adr/A[0-9]*.md` also changes `index.md` and `COMMITTEE_CONTEXT.md`; a PR that changes the allowed dependencies in `policy.toml` also adds or changes an ADR |
| G5 | A PR that changes a `sensitive` path has a valid **evidence block** (below) |
| G6 | A PR that changes `pyproject.toml` or `uv.lock` has a non-empty `## Dependencies` section |

Labels affect G1 and G2 only. No label, variable or file disables G3–G6; `test_rules.py` asserts that every exemption label leaves G3–G6 unchanged.

**Path categories** (`policy.toml`; matched against added, modified, renamed (old and new name) and deleted paths):
- `code` (G3): `src/`, `api/`, `deploy/`, `.github/workflows/`, `.github/actions/`, `documentation/adr/`, and container files at any depth.
- `sensitive` (G5): **all of `src/areopagus/`**; `tests/contract/` and `tests/security/` (the tests of critical controls, created in B1); `api/`, `deploy/`, `.github/`, `.devcontainer/`, `scripts/`, `.claude/settings.json`, `.claude/hooks/`; `.pre-commit-config.yaml`, `.coderabbit.yaml`, `.secrets.baseline`, `Makefile`, `.python-version`, `.gitignore`, `.dockerignore`, `CLAUDE.md`, `pyproject.toml`, `uv.lock`, `documentation/process/COMMITTEE_CONTEXT.md`; container files at any depth **[DEPARTURE D1]**.
- Container files: `(^|/)([Dd]ockerfile|Containerfile)[^/]*$`, `(^|/)[^/]*\.[Dd]ockerfile$`, `(^|/)(docker-)?compose[^/]*\.ya?ml$`.
- Not gated, deliberately: other tests (CI runs them), `.claude/skills/` (user-invoked; cannot bypass CI), other documentation.

The whole package is sensitive because almost all of it is (the owner's review): listing folders risked forgetting the next one. The cost is a committee `pr_review` on every code PR, which matches the volume (H3).

**Evidence block** (G5; written by the committee-review skill in the PR body):

```yaml
committee_review:
  session_id: "<8 hex>"
  review_type: pr_review
  story_id: CVN-N017-EA-S01
  reviewed_base_sha: "<40 hex>"      # PR base commit at review time
  reviewed_head_sha: "<40 hex>"      # PR head commit reviewed (not the synthetic merge commit)
  dossier: documentation/reviews/<file>.md
  dossier_sha256: "<64 hex>"         # digest of the dossier text before its "## Verdict" heading
  verdict: PASSED            # or REJECTED / INCONCLUSIVE with a waiver in the dossier
  reviewed_at: "<ISO 8601, UTC>"
```

What each check proves, and who does it:

| Check | A1–A2 | From Epic D |
|---|---|---|
| Block present, well formed, `review_type: pr_review`, `story_id` equal to the PR's | CI (G5) | CI |
| `reviewed_head_sha` is an ancestor of the PR head (`github.event.pull_request.head.sha`); the only file changed since is the named dossier, and only below its `## Verdict` heading; its text above that heading still has `dossier_sha256` | CI (G5, `git diff`) | CI |
| `verdict` is `PASSED`, or the dossier carries a waiver | CI (G5 with G3) | CI |
| The session exists, is a `pr_review` of that diff, with that verdict | **Owner**, before merge | Automatic, against Areopagus |

So any change after the review, to code, controls or the reviewed dossier text, invalidates the evidence; only the dossier's verdict block may follow it. A merge from the base branch or a rebase after the review also invalidates it, and the PR is reviewed again: simple and conservative. Until Epic D, the session's existence is self-attested text: the owner's check before merging is the control (R11), recorded as a process invariant (A0012 invariant 3).

**Waiver.** Only the owner writes one, under the dossier's verdict block: `**Waiver**: <date> · <blocker ids or "INCONCLUSIVE"> · <reason>`. It covers the named blockers of that dossier and expires with the Story. G3 checks that it is complete; who wrote it is checked by the owner at merge (R11).

**Applicable and candidate policy.** With `pull_request`, the workflow comes from the PR itself (fact 10), so a PR could weaken the checks that judge it. From A2:
- the workflow checks out the base branch's `.github/guardrails/` and `scripts/` into a separate directory and evaluates the PR with that **applicable** policy;
- it also runs the PR's **candidate** policy and its tests, which must pass;
- a change to the policy must satisfy the applicable policy (it is a `sensitive` change, so it needs a review) and prove the candidate's behaviour.

The workflow file itself still comes from the PR. A2 checks whether a repository ruleset can require the guardrail workflow from the default branch; until it can, a PR that edits `.github/workflows/` is caught only by its G5 review and the owner's merge (R10).

**A1 bootstrap exception.** A1 creates the first policy, so there is no applicable policy yet: its PR is evaluated by its own candidate policy only, and the owner's review is the control (R10).

**Identity model** (owner's review, decided 2026-12-22): the coding agent opens PRs under the owner's GitHub identity, so a required code-owner approval would block every PR (fact 10). A2 makes the checks required and keeps merge manual by the owner; no `CODEOWNERS` approval is required, and A1 adds no `CODEOWNERS` file.

**Break-glass** (from A2): if a broken guardrail blocks its own fix, the owner bypasses the ruleset for that one merge, and a `chore(break-glass)` PR recording the reason and the bypassed checks follows within one working day. It is the only exception to A0010 invariant 3 and A0012 invariants 2–3, and it is stated in both. No one else can bypass. Because the agent acts under the owner's identity, `.claude/settings.json` also denies the agent `gh pr merge`, `git push` to `main` and `gh api` calls on rulesets or branch protection.

**Pattern test.** `test_patterns.py` holds at least these cases, run on every PR by `script_tests`:

| Path | `code` | `sensitive` | Why |
|---|---|---|---|
| `src/areopagus/engine/verdict.py`, `src/areopagus/__init__.py`, `src/areopagus/newpkg/x.py` | match | match | whole package |
| `src2/x.py` | no match | no match | near miss |
| `tests/contract/test_x.py`, `tests/security/test_x.py` | no match | match | critical-control tests |
| `tests/unit/test_x.py` | no match | no match | |
| `api/openapi.yaml`, `deploy/chart/values.yaml` | match | match | |
| `Dockerfile`, `deploy/Dockerfile.dev`, `dockerfile`, `Containerfile`, `deploy/api.Dockerfile` | match | match | spellings, nesting |
| `compose.yaml`, `docker-compose.yml`, `deploy/compose.dev.yaml` | match | match | |
| `.github/workflows/ci.yml`, `.github/actions/x/action.yml` | match | match | |
| `.github/guardrails/policy.toml`, `.devcontainer/devcontainer.json`, `scripts/guardrails.py` | no match | match | controls |
| `pyproject.toml`, `uv.lock`, `.python-version`, `.gitignore`, `CLAUDE.md`, `Makefile` | no match | match | |
| `documentation/adr/A0014-verdict.md` | match | no match | |
| `documentation/x.md`, `tests/fixtures/bundle/panel.yaml`, `.claude/skills/x/SKILL.md` | no match | no match | |
| `xDockerfile`, `docs/compose.md`, `.claude/settings.local.json` | no match | no match | near misses; ignored file |

### 3.4 Local private files

Developers may need a local copy of the private bundle and a client-key file to run against the fake model server. They live under a git-ignored `local/` folder:
- it is denied to Claude Code reads;
- it is blocked by the `forbidden-local-files` pre-commit hook;
- it is listed in `.gitignore`.

The framing asked for "deny rules for the local bundle and client files" without naming the folder **[DEPARTURE D3]** (naming only).

## 4. ADR check

- **New ADRs A0001–A0017** (Appendix A): the framing's A0001–A0016 plus A0017 **[DEPARTURE D12]**. Drafts become `active` when this PR merges. ADRs state decisions and invariants; patterns, versions, parameters and file formats live in `policy.toml`, the design document (A3) or configuration, so a library update does not need a superseding ADR.
- **Changed in revision 6** (§12): A0003 (backup volume), A0006 (lists only in `policy.toml`), A0008 (span defaults, other channels), A0013 (states from exports; heartbeat alert), A0014 (defect kinds, consolidator failure, cancellation, SQLite admission, input bound as a B2 exit criterion), A0015 (screen before consolidation), A0016 (`screen` nodes, terminal `record`), A0017 (dispatch intent, admission queue, retention, restore).
- **Changed in revision 5** (details and verification in §11):
  - **A0014**: an expert blocker gives `REJECTED` unless explicitly dismissed, whatever its consolidated severity; mappings validated; mandatory experts; a normative decision table; a property-based test; the review lifecycle; per-attempt reservations; no SDK retries.
  - **A0017**: reservation ledger, unknown-cost handling, restore without budget regain, retention by category, WAL-consistent backup, idempotency rules, RPO and RTO.
  - **A0006 and A0016**: `langsmith` allowed in one module, only to disable tracing; `starlette` and the exact OpenTelemetry packages listed; the list lives in `policy.toml` and changes only with an ADR (G4).
  - **A0008**: third-party log records and span exceptions carry no message or traceback; the sentinel test covers stdout, stderr and stored records.
  - **A0012**: the evidence block, and what CI proves versus what the owner proves.
  - **A0013**: three observability states; authenticated reads stay available during an outage.
  - **A0004**: unambiguous key format, `problem+json` from the middleware, client file reloaded without restart.
  - **A0005 and A0015**: model outputs scanned before they are returned; the forbidden-strings signal stated honestly.
  - **A0001**: every invariant either checkable in the repository or marked *(process)* with its proof.
- **A1 itself**: no code, so A0002–A0005, A0007, A0008, A0013–A0017 have nothing to check yet. A0001, A0006 (pinned Actions, no publish permission), A0009 and A0010–A0012 apply and are respected by the file list.

## 5. Dependencies

**Runtime: none** (no `pyproject.toml` in A1). Runtime packages are pinned in B1 (fact 6, Q1).

Tools pinned by this Story (facts 1, 3, 8, 9): Python `3.14.11`; the devcontainer image by digest; `uv` 0.14.0 by hash in the devcontainer and CI; `actions/checkout` and `actions/setup-python` by SHA; `pre-commit-hooks` v6.0.0 and `detect-secrets` v1.5.0 by commit SHA. The repository's scripts use the standard library only.

**External tooling the process depends on** (not the code): until Epic D, the owner's private governance tooling runs committee reviews with `COMMITTEE_CONTEXT.md` (R3), tracks Story states, and provides the observability check called by `make obs-check`. Its location is a variable in the git-ignored `.governance.mk` (A2); no committed file names it.

## 6. Risks and rollback

| # | Risk | Mitigation |
|---|---|---|
| R2 | A private string slips into a file | `forbidden-strings` hook, failing closed without its list; CI cannot run it (the list is private), so it is local only and `--no-verify` bypasses it: residual, covered by CodeRabbit instructions and a `grep` before each PR. Secrets and private files are also checked in CI (`secrets_scan`, `private_files`) |
| R3 | This dossier cannot be reviewed from this repository until A2 | Reviewed from the governance checkout with `COMMITTEE_CONTEXT.md` ahead of the dossier (Q5). The `pr_review` of this Story's PR is obtained the same way and recorded in the evidence block |
| R4 | `make obs-check` fails until the governance tooling provides its check | Expected under A0013 invariant 4 |
| R5 | A mistake in the Python `qa` job stays hidden until B1 | §7 step 2 proves each step live; B1 removes the skip and repeats it |
| R6 | LangChain and LangGraph releases make fact 6 stale by B1 | A1 pins none of them; B1 re-checks and pins with hashes; G6 |
| R7 | `langsmith` is installed in any case and a stray variable would send dossiers to a third party | A0016: tracing disabled in code, start-up refused on `LANGSMITH_*`, `LANGCHAIN_*`, `LANGGRAPH_*`; egress limited to the model API |
| R8 | Between the A1 merge and A2, checks report but are not required | A2 is the next Story and starts with required checks; the agent never pushes to `main` (A0010 invariant 5) |
| R9 | Claude Code reads `local/` through the shell | `Bash` deny rules for commands naming `local/`; indirection defeats them, so the control is weak: `local/` holds development copies only, never production keys |
| R10 | A PR edits the workflow that judges it | From A2, applicable policy from the base branch; the workflow file itself stays PR-controlled unless a ruleset can pin it (A2 checks); until then, G5 review and owner merge. A1's own PR has no applicable policy (bootstrap exception) |
| R11 | Evidence and waiver lines are self-attested until Epic D | CI checks format, Story, reviewed commit and verdict; the owner checks the session exists before merging (A0012 invariant 3, *process*) |

**Rollback.** Before merge: close the PR. After merge: a revert PR of the squash commit, through the guardrails, or break-glass from A2 if a guardrail blocks its own fix (§3.3). The repository has no deployment, so a revert has no runtime effect.

## 7. Test plan

1. **Committed regression tests**, run by `repo-hygiene` on every PR (`script_tests`):
   - `test_patterns.py`: the table of §3.3;
   - `test_rules.py`: for each of G1–G6, one PR fixture (title, body, labels, changed paths) that fails on that rule only, and one that passes; G1/G2 exemption labels leave G3–G6 unchanged; removing an exemption label or the evidence block after a green run fails again; evidence-block defects one by one: missing, malformed, wrong `review_type`, wrong `story_id`, `reviewed_head_sha` not an ancestor, a code change after it, a change to another dossier after it, a change to the dossier text above `## Verdict` (digest mismatch), a merge from the base branch after it, `REJECTED` without waiver; waiver defects: incomplete, in another dossier; `INCONCLUSIVE` without waiver;
   - `test_pins.py`: one fixture project per rule, each failing on that rule only (`no_lock`, `lock_stale`, `unpinned` for each of the four requirement tables, `non_registry_source` for a git dependency, an extra index, a third-party local path dependency and a third-party editable dependency, `not_allowed`), and passing fixtures: a valid project, a root project locked as `virtual = "."`, and a root project locked as `editable = "."`;
   - `test_hygiene.py`: a failing and a passing fixture for `secrets_scan`, `private_files`, `policy_render_stale` and `adr_index` (addition, rename, deletion).
2. **Scratch branch, not merged** (the real `qa` job needs a real project), each result recorded in the PR with its run link: from the valid fixture, four runs each adding one error (a lint violation, a formatting error, a type error, a failing test). Because every step runs once the environment is ready, each run must show exactly one failing step; any other failing step invalidates the run. Then `src/` without `pyproject.toml` gives `code_without_pyproject`.
3. **CI on the PR**: `repo-hygiene` green; `qa` skipped with its notice.
4. **Guardrails on the PR** (A1 bootstrap exception, §3.3): G1, G2, G4, G6 green; G3 and G5 fail until the dossier's verdict line and the evidence block exist, then pass; editing the body re-runs the workflow (`edited`).
5. **Positive controls, locally**, each must fail: a staged file under `local/`; a staged `clients.yaml`; a staged synthetic fake key; a staged forbidden string, and the hook with its list removed; an ADR missing from the index; a workflow with `uses: …@v1`; a Claude Code `Read` of `local/x`; a Claude Code `gh pr merge` (denied).
6. **Locally, green**: `pre-commit run --all-files`; `make hooks` with and without pre-commit installed; the devcontainer builds and its version check passes.
7. A search for the names of other repositories and systems of the owner over the tree returns nothing. A search for Node toolchain files and configuration (`package.json`, `.nvmrc`, `tsconfig*.json`, `.eslintrc*`, `.prettierrc*`, `setup-node` in workflows) returns nothing; prose that mentions Node is not searched.

## 8. Success criteria

- CI green on the PR; guardrails reporting (§7 step 4); ADR index lists A0001–A0017.
- Every rule of G1–G6 and of the pin check has a failing and a passing committed test (§7 step 1); every `qa` step proven live in isolation (§7 step 2).
- Every positive control of §7 step 5 fails as expected.
- No file names the cluster, a host, a registry, another system's namespace or a key, with three stated exceptions: `example.invalid` in examples; public documentation sites in citations; and the public registries and code hosts that pins require (`mcr.microsoft.com`, `pypi.org`, `github.com` for Actions and hooks).

## 9. Questions for the owner

| # | Question | Recommendation |
|---|---|---|
| Q1 | Where do `pyproject.toml`, `uv.lock` and the LangGraph and LangChain pins land: in A1, in A3 (to validate the bundle schema with Pydantic), or in B1? | **Decided 2026-12-22 by the owner: B1**, with its first code. A3 is documents and a contract file. A1 stays governance-only, but its CI and hooks are already Python (D9) |
| Q2 | Add `src/areopagus/server/`, `scan/` and `engine/` to the sensitive paths of G5 (D1)? | **Decided 2026-12-22 by the owner: yes.** Superseded by Q6 (whole package). The verdict rule, the budgets and the pre-flight scan are the controls that protect money and the integrity of verdicts |
| Q3 | Python 3.14 (bugfix, end of life 2030-10) or 3.15 (released October 2026, end of life 2031-10)? | **Decided 2026-12-22 by the owner: 3.14.11.** The LangChain stack and its compiled dependencies support both, but 3.14 has one more year of use behind it. Moving to 3.15 later is a one-line PR |
| Q4 | (Withdrawn on 2026-12-22: no template origin is recorded.) | — |
| Q5 | Story ids for Epic A and A1–A3, and which committee context reviews this dossier (R3)? | **Decided 2026-12-22 by the owner: a new `areopagus` committee context, self-contained and kept in this repository** as `documentation/process/COMMITTEE_CONTEXT.md` (D10). It is given to the committee ahead of each dossier. Story ids: assigned by the owner in OpenProject |
| Q6 | Which paths are gated? | **Decided 2026-12-22 (owner's review):** all of `src/areopagus/` and the control files are `sensitive` (§3.3) |
| Q7 | Under which GitHub identity does the coding agent open PRs? | **Decided 2026-12-22 (owner's review):** the owner's. Required checks and manual owner merge; no required code-owner approval (§3.3) |

## 10. Departures from the framing dossier

| # | Departure | Where |
|---|---|---|
| D1 | G5 covers all of `src/areopagus/` and the control files, not the five folders of framing §12.2 | §3.3, Q2, Q6 |
| D2 | The cluster runbook is written in C1, with the chart | §3.2 |
| D3 | Local private files go in a git-ignored `local/` folder | §3.4 |
| D5 | First commit on `main` limited to `README.md` and `LICENSE`, made by the owner | §3.1 |
| D8 | A0012 invariant 7: Areopagus does not review changes to its own verdict rule or bundle schema with the code under review | A0012 |
| D9 | CI `qa`, pin check and hooks written for Python in A1, skipped visibly while neither `pyproject.toml` nor `src/` exists | §1, §2 fact 4, §3.2, §7 |
| D10 | The committee review context is a public file of this repository | §3.2, Q5, A0005 |
| D11 | Guardrails G1–G6, waiver, evidence block, applicable and candidate policy, break-glass, defined here and in `policy.toml` | §3.3 |
| D12 | A0017 (review store) added to the framing's ADR list | Appendix A |
| D13 | Stricter verdict rule than framing §5.4 (expert blockers and `manipulation_attempt` read by the code; mandatory experts); a fourth cost cap, service daily | A0014 |
| D14 | During an export outage, authenticated reads remain available; only new reviews and model calls stop (framing §8 stopped all of `/v1/*`). End-to-end proof through Loki is checked outside the service, by a heartbeat alert | A0013 |

D4, D6 and D7 were withdrawn on 2026-12-22.

## 11. Traceability of the revision 4 reviews

All verification methods in this table are planned: none is executed until the Story named in the last column. §12 does the same for revision 6.

Sources: committee sessions `4848fc44` (§1–§3, `REJECTED`), `f7b84400` (§4–§11, `PASSED` with conditions), `5ba7b2d5` (A0001–A0009, `REJECTED`), `9bec0396` (A0010–A0017, `REJECTED`), and the owner's review (`O-` ids). Revision 4 answered sessions `117a6558` and `7dffd0d1`; its traceability table is in revision 4.

| Finding | Change in revision 5 | Verification method (planned) | Story |
|---|---|---|---|
| **A0014 downgrade by coverage** (9bec0396 blocker, O-B1) | Rule: an expert blocker not explicitly dismissed gives `REJECTED`, whatever its consolidated severity; mapping validation; decision table | Property-based test over generated findings and mappings; example tests for each defect | B3 |
| **Cost caps not provable** (9bec0396, O-B2) | A0014 invariant 3 and A0017: per-attempt ledger, unknown cost kept, UTC days, `Decimal`, price-table version, `max_retries=0`, byte-length input bound | Crash, timeout and restart tests on the fake; restore test with open reservations | B3, B5 |
| **LangSmith import contradiction** (O-B3) | A0006 invariant 5 and A0016 invariant 7: one module may import `langsmith`, to disable tracing only | Import check; egress contract test | B1, B2 |
| **Evidence not bound** (4848fc44 blocker 2, O-B4) | Evidence block with reviewed commit; CI and owner roles (§3.3) | `test_rules.py` defect cases | A1 |
| **Single-owner approval; event types** (O-B5) | Identity model (Q7); `types:` list (fact 10) | `test_rules.py`; §7 step 4 | A1, A2 |
| **Guardrails judge themselves** (4848fc44 blocker 1, O-B6) | Applicable and candidate policy from A2; bootstrap exception; R10 | Differential test in A2 (§12, item 10) | A2 |
| **A0008 traceback leak** (5ba7b2d5 blocker) | A0008 invariants 1 and 5 | Sentinel test on exporter, stdout, stderr, stored records, responses | B1 |
| **A0006 starlette, OpenTelemetry list** (5ba7b2d5) | Exact list in `policy.toml`, ADR required to change it | `not_allowed` fixture; import check | A1, B1 |
| **A0001 not met by the drafts** (5ba7b2d5) | Invariants checked one by one; process ones marked with their proof | Reading the drafts | A1 |
| Observability states, reads during an outage (O-M1) | A0013, D14 | Fake collector outage test | B1 |
| Review lifecycle (O-M2) | A0014 lifecycle | State-transition tests | B3 |
| Quorum, mandatory experts, partial failures (O-M3, 9bec0396) | A0014 decision table | Table-driven tests | B3 |
| Retention by category; restore (O-M4, 9bec0396) | A0017 | Retention task test; restore runbook | B3, C1 |
| Scanner signal and rule id (O-M5) | A0015 invariant 2 and consequences | Response test | B4 |
| Disclosure of private prompts in outputs (O-M6) | A0005 invariant 6, A0015 invariant 10 | Synthetic disclosure tests with a canary | B4 |
| Idempotency (O-M7) | A0017 invariant 4 | Concurrent submission test | B5 |
| SQLite recovery (O-M8, 9bec0396) | A0017 | Backup and restore tests; runbook | B3, C1 |
| Test-plan gaps (O-§4, f7b84400): `mypy` targets, `lock_stale`, fixtures, step isolation, G1/G2/G4/G6 negatives, Node search, registries, ADR deletions, package root | §3.2, §3.3, §7, §8 | §7 steps 1–2 | A1 |
| Duplication of normative definitions (O-5.1) | `policy.toml` is the only source; documents link to it | `policy_render_stale` | A1 |
| ADRs too detailed (O-5.2) | Patterns, versions and parameters moved to `policy.toml`, design and configuration | Reading the drafts | A1, A3 |
| Editorial points (O-5.3) | Header, §2, §5, §9, A0015, A0016 corrected | Reading | A1 |
| Docker spellings, `.devcontainer/`, `.python-version`, `.gitignore`, `CLAUDE.md`, `settings.local.json` (4848fc44) | §3.3 categories; `.gitignore` | `test_patterns.py` | A1 |
| CI-side secret and private-file checks; alternate indexes; `check_pins.py` untested (4848fc44) | `secrets_scan`, `private_files`, `non_registry_source`, `script_tests` | `test_pins.py` | A1 |
| `setup-uv` unhashed (4848fc44) | `setup-uv` dropped; `uv` by hash everywhere | Reading `ci.yml` | A1 |
| Break-glass after A2; liveness proofs decay (f7b84400) | §3.3 break-glass; committed tests | `test_rules.py` | A1, A2 |
| Revocation needs an outage (f7b84400, 5ba7b2d5) | A0004 invariant 5: client file reloaded without restart | Reload test | B1 |
| Key format ambiguous; middleware error body (5ba7b2d5) | A0004 invariants 2–3 | Parser and middleware tests | B1 |
| `with_retry`, `with_fallbacks`, `RetryPolicy` not caught by an import ban (5ba7b2d5) | A0007 invariant 4: AST check | AST check on a fixture | B1 |
| `LANGGRAPH_*`; native structured output and `httpx` injection unverified; nodes other than model nodes (9bec0396, 5ba7b2d5) | A0016 invariants 7 and 11; §2 stop rule | B2 verification; failure tests | B2, B3 |
| Image digest not linked to a commit (5ba7b2d5) | A0003 invariant 7 | Runbook record | C1 |
| Deferred, unchanged: alert rules as code and dashboards (C1), drift or parity signal (C3) | — | — | C1, C3 |

## 12. Traceability of the revision 5 reviews

Sources: committee sessions `aac6a6dc` (§1–§3, `REJECTED`), `4fabfe17` (§4–§11, `INCONCLUSIVE`), `363df82b` (A0001–A0009, `REJECTED`), `a69dc1ba` (A0010–A0017, `REJECTED`), and the owner's second review (`O2-` ids). The acceptance criterion is what the named Story must show; all are planned, none executed yet. Accepted decisions are not reopened (owner's second review, §6 of that review).

| # | Finding | Correction in revision 6 | Acceptance criterion | Story |
|---|---|---|---|---|
| 1 | Billed call released after a crash (O2-B1, a69dc1ba blocker) | A0017 invariant 2: `DISPATCH_INTENT` committed before any send; recovery for every state | A crash at each ledger transition on the fake leaves no billed call `RELEASED` | B3 |
| 2 | Input bound is empirical (O2-B1, a69dc1ba) | A0014 invariant 3: bound over the full rendered request plus margin; documented or justified bound per model, else no absolute cap | B2 records, per allowed model, the bound and its source | B2 |
| 3 | SQLite and asyncio queue not atomic (O2-B2) | A0014, A0017 invariant 4: SQLite is the admission queue; notification is an optimisation; atomic claim | Concurrency, lost-notification, failed-commit and saturation tests pass | B3 |
| 4 | Root project rejected by `non_registry_source` (O2-B3) | §3.2: root project `editable`/`virtual = "."` allowed, nothing else local | `test_pins.py`: the seven fixtures of the owner's table give the expected result | A1 |
| 5 | Post-review changes too broad; diff bounds (O2-M1, aac6a6dc, 4fabfe17 conditional) | §3.3: base and head SHAs, dossier path and digest; only the verdict block may change; merge or rebase invalidates | `test_rules.py` evidence defects, including digest mismatch and base merge | A1 |
| 6 | Mapping defect with a dismissed blocker; schema versus mapping (O2-M2) | A0014: two defect kinds; covered-and-dismissed gives `REJECTED` | Decision-table rows pass | B3 |
| 7 | Consolidator failure discards expert blockers; "established" undefined; headline overstated (a69dc1ba) | A0014: `REJECTED` from experts' findings when the consolidator fails; definition; header restated with conditions | Decision-table rows; property and monotonicity tests | B3 |
| 8 | Loki probe outside A0003 egress (O2-M3, a69dc1ba blocker) | A0013 invariant 2: state from exports only; end-to-end proof by a Grafana heartbeat alert outside the service | Export-outage test; alert rule present | B1, C1 |
| 9 | Backup destination outside A0003 egress (a69dc1ba conditional) | A0003 invariant 11, A0017 invariant 6: second volume in the namespace, copied off by the owner | Runbook restore record | C1 |
| 10 | Record-node recursion (O2-M4) | A0016 invariant 11: `record` terminal; store unavailable stops admissions | A failure injected in `record` stops admissions and keeps reservations | B3 |
| 11 | Cancellation scope and semantics (O2-M5) | A0004 `reviews:cancel`; A0014 cancellation | Idempotent cancel, final-state cancel and cancel/complete race tests | B5 |
| 12 | Expert outputs reach the consolidator unscreened (O2-M6) | A0015 invariant 10, A0016 `screen` nodes | A canary in an expert output fails that expert before consolidation | B4 |
| 13 | A2 policy test mis-stated (O2-M7) | Differential test: a candidate policy dropping a G5 obligation, a PR without evidence; the candidate accepts, the applicable refuses, the result blocks | That run recorded in A2 | A2 |
| 14 | OpenTelemetry spans record exceptions by default (363df82b blocker) | A0008 invariant 5: one span helper with both options off | B1 verifies the defaults and the sentinel test passes | B1 |
| 15 | Loggers by name; channels outside `logging`; sentinel scope (363df82b) | A0008 invariants 1, 6, 7 | Sentinel test over all listed channels and injection points | B1 |
| 16 | Unmarked process invariants; "owner review" as proof (363df82b) | A0001 invariants 1 and 5; A0003 invariant 5; A0005 invariant 3; A0007 invariant 6 | Reading the drafts | A1 |
| 17 | Dependency list copied in A0006; `langsmith` per-file rule; dev dependencies; `uvicorn` (363df82b, O2-P2) | A0006 invariant 5: lists only in `policy.toml`, both gated by G4; per-file banned-API exception | `not_allowed` fixtures; import check | A1, B1 |
| 18 | Forbidden-strings hook versus A2 (aac6a6dc blocker) | §1: the list already exists locally, private | `pre-commit run --all-files` green in A1 | A1 |
| 19 | `repo-hygiene` tools not installed by hash (aac6a6dc) | §3.2: `uv` and `detect-secrets` by hash | Reading `ci.yml`; `test_hygiene.py` | A1 |
| 20 | Identity model without technical backing (aac6a6dc) | `.claude/settings.json` denies merge, push to `main`, ruleset calls | §7 step 5 adds a denied `gh pr merge` | A1 |
| 21 | Cascading `qa` failures (O2-P2) | `qa` steps conditioned on a successful `sync` | §7 step 2 | A1 |
| 22 | Break-glass not stated as an exception (O2-P2) | A0010 invariant 1, A0012 invariant 2 | Reading the drafts | A1 |
| 23 | Public URLs and registries (O2-P2) | §8: three stated exceptions | Reading | A1 |
| 24 | Blocker titles kept two years; purge after restore (O2-P2) | A0017 invariants 5 and 6 | Retention and restore tests | B3, C1 |
| 25 | Planned versus done verification; obligations decay (O2-P2, 4fabfe17) | §11 and §12 say "planned"; `CLAUDE_CODE_SESSIONS.md` carries obligations into each Story | Each Story's acceptance criteria include its rows | A1 |
| 26 | CI checks without fixtures (4fabfe17) | `test_hygiene.py` | §7 step 1 | A1 |
| — | Not changed: `wp#<n>` is filled when the owner creates the work package; one-shot proofs of §7 steps 2 and 5 stay one-shot (they need a real project or a real clone), and B1 repeats step 2 with real code | — | — | B1 |

---

## Appendix A — ADR drafts

Each file follows `TEMPLATE_adr.md`. Status `draft` until this PR merges, then `active`. Date 2026-12-15. "Introduced by": `CVN-N017-EA-S01`. Every ADR has a References section pointing to `documentation/design/areopagus.md` (from A3) and the index; references are omitted below for brevity.

### A0001 — ADRs are per-file, numbered, and written in English
*New.*
- **Context.** Decisions are taken in conversation and with an AI agent; reviews need a stable, citable statement of each decision and its rules.
- **Decision.** One Markdown file per decision in `documentation/adr/`, named `A<NNNN>-<kebab-slug>.md`, from `TEMPLATE_adr.md`, listed in `index.md`, in English.
- **Invariants.**
  1. Each ADR has an `Invariants` section. Each item is either a code or configuration invariant, checkable by reading the repository, or a process invariant marked *(process)*, which names its proof artefact: a CI check, a PR record (including the owner's review recorded on the PR), a runbook record or a dossier.
  2. Numbers are never reused or renumbered; a changed decision is a new ADR that supersedes the old one *(process: owner review; deletions and renames are visible to `adr_index`)*.
  3. The index lists exactly the ADR files (CI: `adr_index`), and a PR that changes an ADR also changes the index and `COMMITTEE_CONTEXT.md` (CI: G4).
  4. ADRs are written in English *(process: owner review)*.
  5. An ADR states decisions and invariants. Patterns, versions, parameters and file formats live in `policy.toml`, the design document or configuration, and the ADR refers to them instead of copying them *(process: owner review of each ADR change, G4)*.
- **Alternatives rejected.** One monolithic file (unbounded, noisy diffs); decisions in issues and PR threads (not versioned with the code).
- **Consequences.** Citable decisions; small writing cost.
- **Rollback.** Stop adding ADRs; existing files remain as a record.

*Note: CI's index check globs `documentation/adr/A[0-9]*.md`.*

### A0002 — Areopagus is an API service; its only outbound dependency is the model provider's API, reached through `langchain-anthropic` and the provider's official SDK
*New. Revised on 2026-12-22 after the owner's decision for the LangChain stack (framing revision 2).*
- **Context.** The service sends dossiers to a paid model API. Every additional outbound destination widens what can leak, and every additional library widens what can be compromised. The owner chose the LangChain stack for model calls. LangChain's Anthropic integration runs on the provider's official Python SDK.
- **Decision.** Areopagus is an HTTP API (`/v1/`). Its only outbound application traffic is HTTPS to one model provider's API. It goes through `ChatAnthropic` from `langchain-anthropic`, built in `src/areopagus/model/` on the provider's official `anthropic` SDK and the allowed-host transport of `src/areopagus/egress/`. Areopagus fetches nothing on behalf of callers.
- **Invariants.**
  1. Only `src/areopagus/model/` imports `langchain_anthropic` or `anthropic`. The rest of the code receives a chat model already built.
  2. `langchain-anthropic` is the only LangChain model integration. No `init_chat_model` with a provider chosen at run time, no `langchain-community` integration, no third-party router library or service.
  3. No request field is interpreted as a URL, repository or file to fetch.
  4. The provider credential is read from its mounted file and passed to the client in code. It is sent as a header by the SDK, never in a URL, and never placed in an environment variable that LangChain reads implicitly.
  5. *(process: the plan's verified facts)* Every provider fact relied on (models, parameters, structured outputs, caching, pricing) is cited with the date checked, in the plan of the Story that uses it. Each fact is cited twice: from the provider's documentation, and from the LangChain documentation of the pinned `langchain-anthropic` version, which may expose it differently.
  6. No MCP endpoint is served by this repository; the MCP layer is a client of this API (framing Q7).
  7. The client sets `max_retries=0` and is built on the `httpx` client of `src/areopagus/egress/` (A0003 invariant 3). If the pinned `langchain-anthropic` cannot take that client, B2 stops (plan §2).
- **Alternatives rejected.** The official SDK alone without LangChain (revision 1 of the framing; set aside by the owner in favour of LangGraph and LangChain); a multi-provider router (third-party code holding the key, many egress destinations); hand-written HTTP to the provider; an `/mcp` endpoint in the service (second protocol surface next to a paid key).
- **Consequences.** Small, auditable egress, but a larger dependency tree between the code and the provider. A behaviour of the provider is only usable once `langchain-anthropic` exposes it. A second provider needs a superseding ADR, even though LangChain makes it easy to code.
- **Rollback.** Superseding ADR naming the second provider and its egress control.

### A0003 — Areopagus runs on the owner's cluster in a dedicated, isolated namespace; egress only to DNS, the collector and the model API
*New.*
- **Context.** The owner's cluster provides public HTTPS, certificates and the observability chain. It also runs other systems, and Areopagus is internet-facing and holds a paid key.
- **Decision.**
  - One Deployment, one replica, in a namespace used only by Areopagus.
  - Default-deny NetworkPolicy, with egress restricted to the model API by the option chosen in Story C1 (framing §7.3).
  - Generic Helm chart in this repository; private values elsewhere.
  - Image built from a tagged commit outside this repository and pulled by digest.
- **Invariants.**
  1. The namespace is used by nothing else *(process: the isolation test record of the runbook)*.
  2. Default-deny NetworkPolicy: ingress only from the ingress controller to the API port; egress only to cluster DNS, the collector's OTLP port, and the model API. The model-API rule is (a) an address-range rule limited to the provider's published ranges on TCP 443, or (b) the network plugin's FQDN policy, or (c) an in-namespace egress proxy with a one-host allow list. A rule allowing TCP 443 to any external address is not sufficient on its own. All other egress, to other namespaces, nodes and the cluster API, is denied. *(process: the runbook's isolation test proves each denial with positive controls before deployment.)*
  3. Host restriction is also enforced in the application by `src/areopagus/egress/` (A0002), which refuses any host not on the compiled-in allow list. Libraries that open their own connections (LangSmith among them) are stopped by invariant 2, not by this one.
  4. Pods: `automountServiceAccountToken: false`, non-root, read-only root filesystem, all capabilities dropped, `RuntimeDefault` seccomp, requests and limits, no host mounts. The database lives on a PersistentVolumeClaim.
  5. Secrets are Kubernetes Secrets mounted as files. No secret value, host name, cluster name, registry or namespace of another system appears in this repository (CI: `secrets_scan`; *process*: forbidden-strings hook and owner review).
  6. The chart is generic: host name, image digest, Secret names, collector address and bundle source are required values with no default.
  7. No workflow of this repository builds or pushes an image. The image carries the OCI label `org.opencontainers.image.revision` with the tagged commit, `server_started` reports the same SHA, and the runbook records digest and tag together *(process: runbook record)*.
  8. Only `/v1/*` is routed from the ingress; health endpoints are cluster-internal. FastAPI's generated `/openapi.json`, `/docs` and `/redoc` are disabled in the application (framing §4.1).
  9. `deploy/` is a sensitive path (A0010 invariant 3, A0012 invariant 3).
  10. The Deployment uses the `Recreate` strategy: the old pod stops before the new one starts, so the database never has two writers (A0017).
  11. Backups (A0017 invariant 6) are written to a second PersistentVolumeClaim in the same namespace. The owner copies them off the cluster with their own credentials through the Kubernetes API; the pod needs no egress for backups.
- **Alternatives rejected.** Sharing a namespace with another system (a compromise of one exposes the other's secrets and egress); the generic "TCP 443 anywhere" egress rule alone (does not limit egress to the provider); serverless hosting (dossiers and key at a third party, no access to the observability chain).
- **Consequences.** Isolation is load-bearing and tested. The provider key sits at the cluster's hosting provider. The egress option depends on what the provider publishes and the plugin supports. Queries to cluster DNS remain a possible covert channel for code running in the pod; only this repository's pinned code runs there, and C1 prefers an FQDN policy or an egress proxy. Accepted and recorded in `SECURITY.md`. A rollout is a short outage (`Recreate`).
- **Rollback.** Delete the ingress route; scale to zero; revoke the provider key.

### A0004 — Caller authentication is mandatory; per-client keys, scopes and budgets; no code path issues keys
*New.*
- **Context.** Every accepted request can spend the owner's money and read stored dossiers.
- **Decision.**
  - Each client has a key of the form `areo_<client id>_<secret>`. Only the SHA-256 of the full key is stored, in a client file mounted from a Secret.
  - Each client entry records its scopes (`reviews:create`, `reviews:read`, `reviews:cancel`, `reviews:read_all`, `catalog:read`; `reviews:cancel` covers the client's own reviews only, and `reviews:read_all` gives no right to cancel), its daily budget, its rate limits and an enabled flag.
  - No unauthenticated mode, no admin endpoint.
- **Invariants.**
  1. The server refuses to start if the client file is missing, invalid, or empty of enabled clients.
  2. Keys have the form `areo_<client id>_<secret>`. The client id matches `[a-z0-9]{3,32}` (no underscore), so the key splits unambiguously at its first two underscores; the secret is 43 to 128 URL-safe characters. Keys are generated outside this repository by the owner's private generator, with at least 256 bits from a cryptographic generator *(process: generator and runbook in C1)*. The server checks what it can: at load, every stored hash is 64 lowercase hex characters and client ids are unique and well formed; at request, a malformed key is refused before hashing.
  3. Every `/v1/*` request is authenticated and authorised before any other processing, in a global middleware that runs before routing, never as a per-route FastAPI `Depends`; failure returns 401 or 403 as `application/problem+json` with a stable code (`unauthenticated`, `forbidden`) and no other detail, built by the middleware itself because it runs before FastAPI's exception handlers, and emits `auth_refused`.
  4. Comparison of key hashes is constant-time.
  5. No HTTP path creates, rotates or reveals a key. Client changes are a Secret update: the server re-reads the client file when it changes, validates it, and applies it without restart; an invalid new file is refused with an event and the previous one stays in force.
  6. A client sees only its own reviews unless it holds `reviews:read_all`.
- **Alternatives rejected.** One shared key (no revocation per caller, no per-caller budget); OAuth client credentials in v1 (requires an identity provider not yet chosen, framing Q4); an admin endpoint for keys (a code path that issues credentials); an API management gateway such as Apigee in front of the service, with authentication delegated to it (owner decision of 2026-12-22, framing §7.2). With the hosted variant, dossiers and client keys pass through a second third party before the pre-flight scan (A0015). The hybrid variant keeps its management plane at the vendor and is out of proportion with the volume. Neither replaces authentication in the application or per-review cost budgets (A0014).
- **Consequences.** Revocation takes effect when Kubernetes refreshes the mounted Secret, without an outage.
- **Rollback.** None for "mandatory"; changing the scheme is a superseding ADR.

### A0005 — Panels, prompts and contexts are private and live outside this repository; the API never returns them, and outputs are checked for disclosure
*New.*
- **Context.** The committee's prompts and reference contexts are private assets (A0012 invariant 5).
- **Decision.** Scope: this ADR covers the bundle that the running service loads; the committee review context of this repository (`COMMITTEE_CONTEXT.md`) is public by construction and is not part of a bundle. Panels, prompts and contexts form a bundle built from a private repository, validated by the schema of this repository, and mounted read-only into the pod. This repository holds only the schema, one synthetic panel and one synthetic context under `tests/fixtures/bundle/`.
- **Invariants.**
  1. No real prompt, panel or context is committed *(process: owner review; fixtures are synthetic, A0009 invariant 4)*.
  2. The server refuses to start if the bundle is missing or invalid, references a model not on the allowed list, or a model with no price entry (A0014 invariant 3).
  3. `GET /v1/panels` and `GET /v1/contexts` return names, roles, models and versions only, never prompt or context text. Private prompts hold no secret *(process: review of the private bundle repository)*.
  4. The bundle version is recorded in every review result.
  5. The local copy used in development lives in the git-ignored `local/` folder.
  6. Model outputs can quote their instructions, so outputs are scanned before they are stored or returned (A0015 invariant 10): each private prompt carries a canary string, and an output containing a canary or a long verbatim span of a prompt fails the review with `output_rejected`. Partial paraphrase cannot be detected and is a residual risk in `SECURITY.md`.
- **Alternatives rejected.** Prompts in this public repository (publishes private assets); prompts in a Kubernetes Secret edited by hand (unversioned, unreviewed).
- **Consequences.** Two repositories to keep in step; the schema is the contract between them.
- **Rollback.** Superseding ADR if the owner decides to publish the prompts.

### A0006 — Minimal, exact-pinned dependencies; no release automation; Actions pinned by SHA
*New.*
- **Context.** Supply-chain compromise of a dependency would expose a paid key and private dossiers. The LangChain stack brings a large, fast-moving tree of transitive dependencies.
- **Decision.** Exact versions in `pyproject.toml` and a committed, hash-locked `uv.lock`. Installs with `uv sync --locked`. No publishing workflow, third-party Actions pinned by SHA, base images pinned. The image is built by the owner outside this repository and pushed to a private registry.
- **Invariants.**
  1. Every dependency in `pyproject.toml`, runtime and development, is pinned with `==`.
  2. `uv.lock` is committed with hashes, and CI fails when it is out of sync (`uv sync --locked`). The image installs from the lockfile only.
  3. No workflow has `packages: write`, `id-token: write` or a publish or image-push step.
  4. Every third-party `uses:` references a 40-character SHA.
  5. A direct runtime dependency is a distribution that provides a module imported by `src/`, or the server process that runs it (`uvicorn`); the standard library and `areopagus` itself are excluded. The allowed runtime and development dependencies are listed in `policy.toml` only, not copied here; a change to either list needs an ADR in the same PR (G4). CI enforces them (`not_allowed`). From B1, an import check fails if `src/` imports a module whose distribution is not declared; `langchain_community` and `langgraph.prebuilt` are banned everywhere, and `langsmith` everywhere except `src/areopagus/observability/tracing_policy.py` (ruff banned-API with one per-file exception).
  6. A PR that changes dependencies has a `## Dependencies` section (CI: G6) explaining why, including the changelog of every LangChain or LangGraph package it moves *(process: owner review of the content)*.
  7. CI runs a vulnerability audit of the lockfile from Story B1.
- **Alternatives rejected.** Version ranges with automatic updates (silent drift); a workflow that publishes images (a release pipeline to protect).
- **Consequences.** Manual updates, more frequent with LangChain's release pace.
- **Rollback.** Superseding ADR stating the compensating control.

### A0007 — No silent fallback
*New.*
- **Decision.** Invalid configuration, an invalid bundle, an invalid model output, an unexpected provider response, a model fallback not declared by the panel, or an interrupted review produces an explicit error or failure state, never a default.
- **Invariants.**
  1. Configuration and bundle are validated at start-up; a missing required value stops the process naming the variable, never its value.
  2. Request bodies are validated against a strict schema; unknown fields are rejected (`extra="forbid"` on every Pydantic request model). Validation errors are returned as `application/problem+json` through replaced FastAPI error handlers, never as FastAPI's default `422` body.
  3. An expert output that does not validate against its Pydantic schema marks that expert `failed` with a code; it is never repaired. `OutputFixingParser`, `RetryOutputParser` and any re-prompt with the validation error are not used.
  4. A refusal, a truncated output or a provider error marks the attempt `failed`. No hidden retry or fallback: the SDK runs with `max_retries=0`; `with_retry`, `with_fallbacks`, LangGraph `RetryPolicy` (`retry_policy` on a node) and any provider parameter that lets the provider switch models (their names are listed in the design document) are not used; an AST check enforces all of them from B1. A retry or a fallback model, if the panel declares one, is a separate node of the graph behind its own gate and its own reservation (A0014 invariant 3, A0016 invariant 3), recorded in `models[].attempts` and `models[].fallback_used`.
  5. Reviews found `running` or `queued` at start-up are marked `failed`, code `interrupted`, with their spent cost (zero for `queued`); they are not retried or resumed automatically, even from a LangGraph checkpoint (A0016).
  6. No `except` swallows an error without emitting an event and re-raising or returning an error state. Ruff rules `BLE001` (blind except) and `S110` (`try`-`except`-`pass`) enforce the common cases from B1; other cases *(process: code review on the PR)*.
- **Alternatives rejected.** Best-effort defaults (hide misconfiguration); silent retry of failed experts (spends money and hides failures).
- **Consequences.** More explicit failure states.
- **Rollback.** Not applicable; individual optional defaults documented in the design doc.

### A0008 — Structured logging; no artifact, question, prompt or finding content anywhere in telemetry
*New.*
- **Decision.** One `log_event(name, **fields)` helper emits OpenTelemetry log records (A0013) and mirrors `event=<name> key=value` on stdout. No `print` and no direct `logging` call in `src/` outside it. LangGraph and LangChain events reach telemetry only through a callback handler of this repository that calls the helper.
- **Invariants.**
  1. No `print` and no `logging` call in `src/` outside the helper (lint rule). The content-dropping handler is installed on the **root logger**, so every library logger, whatever its name, keeps only the logger name, the level and the exception type: no message, arguments or traceback. Uvicorn runs with that logging configuration and without access logs.
  2. The following are never in a field: an API key, a client key or its hash, an `Authorization` header, the artifact, its title, the question, a prompt, findings text, consolidation text, or `reference` values other than the project label.
  3. Every review emits `review_requested` and a terminal event (`review_completed`, `review_failed`, `review_refused`) with `review_id`, `client_id`, `duration_ms`, `outcome` and, on failure, `code`.
  4. Start-up emits `server_started` with build SHA, version, auth mode, panel and context versions.
  5. Error events, `problem+json` bodies, span attributes and failure records carry a stable `code` and the exception's type name only, never its message, a validation error's `input`, a provider error body or a traceback. Spans are created only through one helper of this repository, which passes `record_exception=False` and `set_status_on_exception=False` and sets the status description to the code, because OpenTelemetry's span context managers record exceptions by default (B1 verifies the defaults for the pinned version).
  6. Channels outside `logging` are closed at start-up: `logging.captureWarnings(True)`; `sys.excepthook`, `threading.excepthook`, `sys.unraisablehook` and the event loop's exception handler route to `log_event` with the type only; `logging.lastResort` is replaced. A failure before this configuration is in place exits with a fixed message and no traceback.
  7. The sentinel test injects a sentinel string into every caller-controlled field (artifact, title, question, `reference`, the `Authorization` header) and into the fake provider's error bodies and outputs, then forces each failure path listed in the design document. It asserts that the sentinel appears nowhere in the in-memory exporter, captured stdout and stderr, response bodies, or the failure fields of stored records (content tables hold content by design, A0017).
- **Alternatives rejected.** Free-form messages and exception text (leak-prone: Pydantic, parser and provider errors can quote the input); a general logging library (redundant with OpenTelemetry); LangSmith as the tracing tool (sends content to a third party, A0016).
- **Consequences.** Debugging content issues needs the fake model server, not logs.
- **Rollback.** Not applicable.

### A0009 — Public repository hygiene
*New.*
- **Decision.** No secret, real host name, cluster name, registry, account identifier, key or personal identifier is ever committed. Secret scanning runs before each commit and in CI.
- **Invariants.**
  1. `.env`, `local/`, `secrets/` and database files are git-ignored; only `.env.example` with fake values is committed.
  2. Pre-commit runs secret detection with a committed baseline, private-key detection and the forbidden-strings hook.
  3. Examples use `example.invalid`.
  4. Test fixtures, including bundles and dossiers, are synthetic *(process: owner review; the forbidden-strings hook and `secrets_scan` catch known private values)*.
  5. CI checks that no secret and no private file is tracked (`secrets_scan`, `private_files`), independently of local hooks.
- **Alternatives rejected.** A private repository (the owner chose public; hygiene is needed either way); relying on review alone (one missed commit is irreversible).
- **Consequences.** Deployment-specific files are created on the private side.
- **Rollback.** On a leak: rotate first, then rewrite history.

### A0010 — Story-driven process with gated reviews
*New.*
- **Decision.** Stories through the eight states of `STORY_WORKFLOW.md`; a plan dossier reviewed before implementation; every change through a PR, squash-merged by the owner.
- **Invariants.**
  1. No commit on `main` other than squash merges of pull requests, except the owner's initial commit of an empty repository. The owner's break-glass merge (plan of A1, §3.3) is the only exception to invariant 3, and is followed by a recorded `chore(break-glass)` PR.
  2. PR title is a conventional commit and references a Story id unless labelled `docs`, `chore` or `trivial`.
  3. A PR that changes a `code` path of `.github/guardrails/policy.toml` references a plan dossier of the same Story whose verdict line is `PASSED`, or `REJECTED` or `INCONCLUSIVE` with the owner's waiver (CI: G3).
  4. One Story `In progress` at a time *(process: the tracker's state history)*.
  5. The agent never merges and never pushes to `main`.
- **Alternatives rejected.** Direct commits for small changes (hide changes from review); a lighter process (one process for all of the owner's projects).
- **Consequences.** Overhead on trivial changes, mitigated by label exemptions.
- **Rollback.** Lighten gates through a superseding ADR; the PR-only rule stays.

### A0011 — OpenProject is the orchestrator; identifiers only; Areopagus itself never contacts it
*New.*
- **Decision.** OpenProject tracks Stories; GitHub holds code and reviews; they are linked by identifiers only. The running service has no OpenProject client, credential or address. Logging a review as a meeting is done by the caller from the exported record.
- **Invariants.**
  1. No OpenProject address, link or screenshot appears in any committed file, commit message, pull request, issue or comment of this repository.
  2. This repository has no GitHub Actions secret and no workflow that contacts OpenProject.
  3. No Story work starts without a Story in the active OpenProject version whose state allows it; state changes are made only through the governance tooling, each with a verdict and evidence *(process: the tracker's state history)*.
  4. The OpenProject credential is read by the governance tooling from its own private location; it is never copied into this working tree, never exported in the shell used by the coding agent, and never printed *(process: the governance tooling's own checks)*.
  5. Tool output pasted into a pull request or issue is checked for addresses first; the local forbidden-strings pre-commit hook is installed on every clone that has access to the governance tooling *(process: `make hooks`)*.
  6. A GitHub issue exists for each Story and carries its Story id in the title; the link from OpenProject to GitHub is stored in OpenProject, never the reverse.
  7. No source file under `src/` references OpenProject, its API or a tracker credential.
  8. `reference` fields are opaque labels, stored and returned, never used to contact anything.
- **Alternatives rejected.** Service-side meeting logging (a second egress destination and a tracker credential in the cluster); GitHub Issues as tracker (splits the portfolio).
- **Consequences.** Callers keep the logging step.
- **Rollback.** Superseding ADR.

### A0012 — Committee reviews apply to this repository too; until Areopagus v1 is live, through the existing governance tooling
*New.*
- **Decision.** Plan dossiers are reviewed before implementation, and PRs on sensitive paths before merge. Until Epic D switches the tooling to Areopagus, reviews run through the private governance tooling with an `areopagus` context. The committee is advisory; the owner decides.
- **Invariants.**
  1. Every plan dossier ends with a verdict block: `PASSED`, `REJECTED` or `INCONCLUSIVE`, date, 8-hex session id, meeting number, blockers, owner's decision, and an optional waiver line in the format of guardrail G3.
  2. `REJECTED` and `INCONCLUSIVE` block the next step until a re-run gives `PASSED` or the owner writes a waiver in the dossier. G3 enforces it on PRs. The owner's break-glass merge is the only exception to this invariant and to invariant 3, recorded as in A0010 invariant 1.
  3. A PR that changes a `sensitive` path of `.github/guardrails/policy.toml` carries a `committee_review` evidence block for a `pr_review` session, bound to the Story and to the reviewed commit; a code change after that commit invalidates it (CI: G5). That the session exists and covers that diff is checked by the owner before merging until Epic D, then automatically *(process: owner merge)*.
  4. Dossiers are self-contained and public: nothing that may not be sent to an external model provider.
  5. Session records, prompts and retrieved knowledge are never committed.
  6. Each session is logged as a meeting linked to the Story before the Story changes state *(process: the meeting number in the verdict block)*.
  7. Areopagus never reviews a PR that changes its own verdict rule or graph (`src/areopagus/engine/`) or its bundle schema with a bundle built from that same PR: such reviews run against the deployed version.
- **Alternatives rejected.** Owner-only review (no second perspective); waiting for Areopagus v1 before any review (no review of the foundations).
- **Consequences.** Dependence on the private tooling until Epic D.
- **Rollback.** Superseding ADR.

### A0013 — Full observability chain, fail-closed; no new model call while the export path is unavailable
*New. Revised in revision 6.*
- **Decision.** OpenTelemetry → collector → Loki → Grafana, a precondition at start-up, at runtime, at deployment and in skills. Service name `areopagus`.
- **Invariants.**
  1. Start-up refuses without OTLP export configured, or if `server_started` is not accepted by the collector within the timeout.
  2. The service knows only what it can observe within A0003's egress: the outcome of its own exports to the collector. Three states, reported by health:

     | Situation | State |
     |---|---|
     | Start-up, before the collector has accepted `server_started` | `UNAVAILABLE` |
     | Last export accepted within the export interval | `HEALTHY` |
     | Exports failing for less than the grace period | `DEGRADED` |
     | Exports failing beyond the grace period | `UNAVAILABLE` |

     `HEALTHY` and `DEGRADED` admit new reviews; in `DEGRADED`, events are buffered in memory up to a bound and the state is visible on health. In `UNAVAILABLE`, `POST /v1/reviews` answers 503 `observability_unavailable`, no new model call starts, running reviews stop between calls with that code and their spent cost, and authenticated reads stay available, logged on stdout by `log_event`. Recovery to `HEALTHY` needs one accepted export.
  2a. End-to-end proof (collector → Loki → Grafana) is not observed by the service, which has no route to Loki. It is checked outside it: at deployment (invariant 3) and continuously by a Grafana alert on the absence of the service's periodic `heartbeat` event for two intervals, which notifies the owner *(process: alert rule as code in `observability/`, C1)*. The owner can then stop admissions by scaling to zero.
  3. A deployment is finished only when `server_started` with the deployed build SHA is found in Grafana *(process: the runbook's deployment record)*.
  4. Every governance skill starts with `make obs-check`.
  5. Python OpenTelemetry API and SDK, and standard `OTEL_*` configuration only; LangSmith's OpenTelemetry integration is not used.
  6. Golden fields: `event`, `outcome`, `code`, `duration_ms`, `request_id`, `build_sha`, `auth_mode`, `client_id`, `review_id`, `session_id`, `panel`, `expert`, `model`, `input_tokens`, `output_tokens`, `cache_read_tokens`, `cost_usd`.
  7. No content in attributes (A0008); secret-like attribute names are redacted by the emitter.
  8. Dashboards are JSON under `observability/dashboards/`, with no address.
  9. Collector address and credentials are runtime configuration only; credentials are read from a mounted file, never from an `OTEL_*_HEADERS` variable.
  10. Tests use the in-memory exporter; it is the only context without the chain.
- **Alternatives rejected.** Best-effort telemetry (a broken chain hides spend and abuse); stdout scraping (no start-up guarantee).
- **Consequences.** An export outage beyond the grace period stops new reviews. A break between the collector and Loki does not stop the service; it is caught by the heartbeat alert and the owner.
- **Rollback.** Relax invariant 2 to a warning through a superseding ADR; invariants 1 and 3 stay.

### A0014 — Reviews are asynchronous jobs with a deterministic verdict rule and capped spend
*New. Revised in revisions 4, 5 and 6 after the committee and owner reviews.*
- **Context.** A review takes minutes and spends money. The verdict must not be the free text of a model that has just read an untrusted artifact, and the consolidator is such a model: it must not be able to make an expert's blocker disappear, by dropping it, renaming it or lowering its severity.
- **Decision.**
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
- **Invariants.**
  1. The verdict is computed by a versioned rule in `src/areopagus/engine/`, in a node that makes no model call, from the experts' structured findings, the consolidated items and their mappings, the quorum, the mandatory experts and the `insufficient_evidence` flag. No model output field is copied into `verdict`. Property: **if any established blocker or `manipulation_attempt` exists, the review is never `PASSED`**. A property-based test (Hypothesis) generates findings, items, mappings, dismissals, quorums, mandatory experts, expert failures, `insufficient_evidence` and adversarial consolidator outputs, and asserts the property and its monotonicity (adding a blocker never improves the verdict). Example tests cover every row of the decision table, and tests of the plumbing check id assignment, state extraction and the export.
  2. Quorum and mandatory experts are panel settings; the default quorum is all experts (framing H4). A failed expert is listed with its code.
  3. Spend is capped by reservation (ledger in A0017). Every model call has an explicit `max_tokens`, and the SDK runs with `max_retries=0` (A0007 invariant 4). Before each call, the gate reserves a worst case: an input bound over the **full rendered provider request** (private prompt, context, delimiters, artifact, expert findings, structured-output schema) plus a fixed provider-overhead margin, plus `max_tokens` of output, at the highest applicable price of the panel's price table (cache writes included). Amounts are `Decimal`; days are UTC; the price-table version is recorded. The reservation is taken atomically against all four caps (`BEGIN IMMEDIATE`) or the review stops with `budget_exceeded`. A reservation is never released because a call timed out, a review failed or the process restarted: when actual usage cannot be established, the full reservation stays charged until reconciled.
     **The input bound is a B2 exit criterion.** B2 must establish, for each allowed model, a bound documented by the provider or a conservative bound justified by the provider's tokenizer documentation, not only an empirical check on a corpus (which is a test, not a proof). Until a model has such a bound, it is not allowed in a panel with an absolute cap; otherwise the cap is documented as an estimate for that model.
  4. `budget_usd` in a request can lower, never raise, a cap.
  5. `Idempotency-Key` is required on creation (A0017 invariant 4).
  6. No webhook or callback in v1.
  7. Verdict rule, panel and price-table versions, and for each call the model id returned by the provider, are recorded in every result.
  8. The `committee-session` export is a mapping of a `completed` review, with `engine: "areopagus"` and `export_version: 1`. Fields that only today's engine produces are present with explicit empty values, never invented. A review that is not `completed` is not exportable (409). Its consumer is the governance tooling's meeting logging; the dossier's verdict line, checked by G3, is written by the owner from the export. A contract test validates every export against the schema of A3; consumer tests are part of Epic D.
  9. Every model call has a timeout and every review a total timeout, from configuration. Admission beyond the queue capacity answers 503 `queue_full`.
- **Alternatives rejected.** Synchronous HTTP; a model-decided verdict; a verdict from consolidated items only (revision 3); coverage without severity preservation (revision 4); a consolidator failure that discards the experts' blockers (revision 5); SDK retries; checking spend only between calls; releasing reservations on failure; an in-memory queue as the source of truth (revision 5: a commit and an enqueue cannot be atomic).
- **Consequences.** Callers poll. One manipulated expert can still stay silent: other experts, mandatory experts and the code rule are the controls; residual in `SECURITY.md`. A consolidator can still move `REJECTED` to `INCONCLUSIVE` by a recorded dismissal, which blocks like `REJECTED` (A0012) until the owner decides. Reservations are conservative.
- **Rollback.** Superseding ADR.

### A0015 — Submitted artifacts are untrusted: pre-flight scan before leaving the cluster, injection-resistant review
*New.*
- **Context.** Dossiers are written largely by AI agents and may contain secrets by accident, or instructions aimed at the reviewers.
- **Decision.**
  - Before any model call, every caller-controlled field (artifact, title, question, `reference` labels) is scanned for secret patterns, high-entropy strings and a private forbidden-strings list. A match refuses the review with `artifact_rejected` and a rule category.
  - Every caller-controlled field is passed to models as delimited data, with an explicit instruction that it is data.
  - Experts have a `manipulation_attempt` finding category. The verdict rule turns any such finding into `REJECTED` in code (A0014), whatever the consolidator does.
- **Invariants.**
  1. No model call happens for a review whose scan has not passed.
  2. The matching text is never logged, stored in telemetry or returned. The response gives a category only (`secret_pattern`, `high_entropy`, `forbidden_string`), never the rule or list entry. This reduces disclosure; acceptance or refusal of a submission remains an observable signal, mitigated by per-client rate limits and an alert on repeated `forbidden_string` refusals.
  3. The forbidden-strings list is a mounted Secret, never in this repository.
  4. Expert and consolidator outputs are schema-constrained (A0007 invariant 3).
  5. The test suite includes synthetic injection dossiers that must surface a blocker with the scripted fake model. This proves the plumbing only; robustness of real models is measured by a synthetic injection set run in C3 and recorded, not claimed by CI.
  6. Size limits (artifact, question, title) are enforced before the scan.
  7. Delimiters are generated per request from a random nonce; any occurrence of the delimiter in a field is refused before the call.
  8. The scan runs on the raw text and on a normalised copy: Unicode NFKC, JSON strings decoded for `json` artifacts, common escapes undone. Hex strings of 40 or 64 characters are allowed only in the narrow contexts defined and tested in B4 (a `sha256:` prefix, a git object id in a `diff` header); elsewhere they are scanned like any string.
  9. The server refuses to start if the forbidden-strings file is missing or empty.
  10. Outputs are screened before any further use: each expert's output is validated and scanned (same rules plus the prompt canaries of A0005 invariant 6) **before it is passed to the consolidator**, and the consolidator's output before it is stored or returned. A match marks that expert `failed` with `output_rejected` (counted against the quorum, A0014), or, for the consolidator, is handled as a consolidator failure (A0014). Expert findings given to the consolidator are untrusted data, framed with per-request delimiters like the artifact.
- **Alternatives rejected.** Relying on callers to clean dossiers (a convention, not a control); a model-based secret detector (sends the secret to the provider to find it).
- **Consequences.** Some legitimate dossiers may be refused by false positives; the category tells the caller what kind of content to look for, not where.
- **Rollback.** Superseding ADR; the scan should not be removed, only tuned.

### A0016 — The review engine is a LangGraph graph over LangChain chat models; nodes are this repository's code; LangSmith only disabled, no LangGraph Platform, no tools for experts
*New (framing revision 2, owner decision of 2026-12-22).*
- **Context.** The owner chose LangGraph to orchestrate the panel and the LangChain stack for model calls. LangGraph brings fan-out, bounded concurrency, typed state and conditional routing. The LangChain ecosystem also brings things that would break Areopagus's other decisions:
  - hosted tracing (LangSmith), which would send dossiers to a third party;
  - a hosted runtime (LangGraph Platform / LangSmith Deployment, where tracing is on by default);
  - prebuilt agents and tool-calling loops, which an artifact could manipulate;
  - checkpoints that resume runs.
- **Decision.**
  - `src/areopagus/engine/` holds one compiled `StateGraph` with a typed state: `gate → expert × N (Send) → screen → gate → consolidate → screen → verdict → record` (framing §5.6). `screen` nodes validate and scan model outputs (A0015 invariant 10) and make no model call.
  - Each node is a function of this repository. Model nodes make exactly one `ChatAnthropic` call (A0002). A fallback model declared by the panel is its own node, reached through a gate.
  - LangGraph and LangChain run as libraries inside the Areopagus process, with no hosted LangChain service.
- **Invariants.**
  1. No prebuilt agent (`create_react_agent`, `create_agent` or similar), no `ToolNode`, no `bind_tools` on an expert or consolidator model, no third-party subgraph. Experts have no tools. Structured output uses the provider's native structured-output parameter, not a forced tool call; if the pinned `langchain-anthropic` cannot do that, B2 stops (plan §2).
  2. The `verdict`, `gate` and `screen` nodes make no model call. Only the `verdict` node writes the verdict (A0014).
  3. Every model node, fallback nodes included, is preceded by a `gate` that reserves the budget (A0014 invariant 3) and checks the observability state (A0013 invariant 2). It routes to `record` with a failure code instead of starting the call.
  4. Concurrency of expert nodes is bounded by the run's `max_concurrency`, set from configuration.
  5. No checkpointer in v1 (framing Q13). If one is added by a later ADR, it never resumes a run automatically (A0007 invariant 5). It holds no data that the review store does not hold.
  6. No LangGraph `interrupt` and no human-in-the-loop step inside a review.
  7. LangSmith tracing is disabled in code: only `src/areopagus/observability/tracing_policy.py` imports `langsmith`, and only to disable tracing globally at start-up and to open the tracing-disabled context in which every graph run executes (plan §2 fact 7). The server refuses to start if any environment variable whose name starts with `LANGSMITH_`, `LANGCHAIN_`, `LANGGRAPH_` or `ANTHROPIC_` is set. The model client's `httpx` transport is built with `trust_env=False`. No LangSmith key exists for this service.
  8. Not used anywhere, in deployment or in development: LangGraph Platform, LangSmith Deployment, LangGraph Server, LangGraph Studio, `langgraph-cli`.
  9. The graph's structure (nodes and edges) is covered by a unit test. Any change to it is a change to `src/areopagus/engine/`, which is a sensitive path (A0012 invariant 3).
  10. A contract test runs a full review on the fake model server and asserts that the process opened connections to no host other than the fake provider.
  11. No node raises. A provider error, refusal, timeout or invalid output in a model node, and any error in a gate, screen or verdict node, becomes a typed failure in the state routed to `record`; one failing expert of a `Send` fan-out does not abort the run. **`record` is terminal**: its own failure never routes back to it. If durable recording fails, the run stops, the service stops admitting reviews (503 `store_unavailable`, A0017 invariant 7), open reservations stay held, and recovery follows the store reconciliation procedure of the runbook. A cancellation stops the run between nodes. Tests fail each node in turn, including `record`.
- **Alternatives rejected.**
  - The official SDK with a hand-written `asyncio` orchestration (revision 1; set aside by the owner).
  - LangChain's prebuilt agents (unbounded loops and tool calls driven by an untrusted artifact).
  - LangSmith for tracing (a third party receives dossiers; the observability chain is A0013's).
  - LangGraph Platform for hosting (dossiers and key off the owner's cluster, tracing on by default).
- **Consequences.**
  - A larger dependency tree, pinned and audited (A0006).
  - Fast upstream releases make updates more frequent.
  - The graph is readable as a diagram, and the expert fan-out is not hand-written.
  - `langsmith` is installed because `langchain-core` depends on it; it is used only to disable tracing.
- **Rollback.** Superseding ADR. The node functions are plain Python, so they can be rewired with `asyncio` without a change in behaviour.

### A0017 — The review store: SQLite on one volume, one writer, admission queue, spend ledger, explicit lifecycle
*New in revision 4 (D12), completed in revisions 5 and 6.*
- **Context.** The store holds dossiers, findings, spend, reservations, idempotency keys and the admission queue. The framing chose SQLite on a persistent volume with one replica (framing §5.3, H3). PostgreSQL would be premature at this volume.
- **Decision.** One SQLite database through the standard `sqlite3` module, on a PersistentVolumeClaim, written only by the single Areopagus pod, in `src/areopagus/store/`. Writes are serialised through one connection owned by the store.
- **Invariants.**
  1. Only `src/areopagus/store/` opens the database. WAL mode, an explicit `busy_timeout`, and every multi-row change in one transaction; reservations, admissions and claims use `BEGIN IMMEDIATE`.
  2. **Spend ledger.** Each model call attempt has a row: `RESERVED` (amount held, nothing sent) → `DISPATCH_INTENT` (amount held; the request **may** have been sent) → `SETTLED` (actual cost from the provider's usage) or `UNKNOWN` (usage never received: full amount held until the owner reconciles it against the provider's usage report); `RESERVED` → `RELEASED` only when the call was certainly not sent. **`DISPATCH_INTENT` is durably committed before any network operation that could submit the request; no provider request starts while its row is `RESERVED`.** Recovery at start-up, for every state: `RESERVED` → `RELEASED` (nothing was sent); `DISPATCH_INTENT` → `UNKNOWN` (it may have been sent: conservative); `SETTLED`, `RELEASED`, `UNKNOWN` unchanged. Daily spend is the sum of held and settled amounts per UTC day. Tests crash the process at each transition on the fake provider.
  3. The schema has a version table. Migrations are forward-only, run at start-up, and each is backward compatible with the previous image; otherwise the runbook's rollback is a restore.
  4. **Admission and idempotency.** One `BEGIN IMMEDIATE` transaction checks capacity (503 `queue_full` if full), inserts the `Idempotency-Key` (unique per client) and creates the `queued` review; the `202` is sent after the commit, and only then is the worker notified. A worker claims a review with one conditional update `queued → running`; a lost notification is covered by a periodic scan of `queued` rows. The body is compared after canonicalisation (JSON keys sorted, no insignificant whitespace). Same key and body: the existing review is returned, whatever its status. Same key, different body: 409. A key expires 24 hours after its review reaches a final status, never before. At start-up, `queued` and `running` reviews become `failed`, code `interrupted` (A0007 invariant 5). Tests cover concurrent submissions with one key, a lost notification, a failed commit and simultaneous saturation.
  5. **Retention**, from configuration: artifact, question, title, findings, consolidation text and blocker titles 90 days; verdict, blocker counts and categories, costs, metrics and versions kept longer (default two years); idempotency keys as in invariant 4; backups 30 days. Purging is a scheduled task in the process, emitting counts only.
  6. **Backup and restore.** A daily online backup with SQLite's backup API (consistent under WAL), encrypted with a key held by the owner outside the cluster, written to a second volume in the namespace (A0003 invariant 11). RPO 24 hours, RTO 4 hours. After a restore, before reads are reopened: expired data is purged, and today's service and client spend is set to the daily caps until the owner reconciles it with the provider's usage report, so a restore never gives back budget. *(process: the runbook records a restore test with open reservations before go-live and after each schema change.)*
  7. A full volume, a failed write of the `record` node, or a failed integrity check (`PRAGMA quick_check` at start-up) stops admissions (503 `store_unavailable`) and emits an event; the database is never truncated or recreated; recovery follows the runbook's reconciliation procedure.
  8. The database never leaves the namespace except as an encrypted backup copied by the owner, and is never committed (A0009).
- **Alternatives rejected.** PostgreSQL (framing Q5); an in-memory queue as the source of truth; keeping artifacts and findings forever; releasing reservations on restart; writing the dispatch state after sending.
- **Consequences.** One replica and short outages at rollout (A0003 invariant 10). A crash between the dispatch-intent commit and the send leaves a conservative `UNKNOWN`. Unreconciled `UNKNOWN` rows reduce the day's budget until the owner acts.
- **Rollback.** Superseding ADR; data moves by export and import.

---

## Verdict

**Verdict**: `REJECTED` · **Date**: 2026-12-22 · **Committee session**: `a69dc1ba` · **Meeting**: `meeting#<n>`

**Blockers**: revision 5 sessions `aac6a6dc`, `363df82b` and `a69dc1ba` (`REJECTED`), `4fabfe17` (`INCONCLUSIVE`); corrected in revision 6, §12 rows 1, 8, 9, 14, 18.

**Owner decision**: revision 6 accepted after the owner's own review; no further committee review.

**Waiver**: 2026-12-22 · blockers of `aac6a6dc`, `363df82b`, `a69dc1ba` and the `INCONCLUSIVE` of `4fabfe17` · corrected in revision 6 (§12) and checked by the owner's review
