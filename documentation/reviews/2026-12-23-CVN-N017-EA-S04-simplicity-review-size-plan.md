# Plan — `CVN-N017-EA-S04` — Simplicity rules and review dossier size policy

**Story**: `CVN-N017-EA-S04` (Epic A — Foundation, Story A4) · **wp**: `wp#290` · **Issue**: #12 · **Date**: 2026-12-23 · **Revision**: 2

> Self-contained and public: nothing that may not be sent to an external model provider (A0012 invariant 4). No host, cluster, registry, key, real prompt, personal data or content of another repository. Every departure is marked **[DEPARTURE Dn]** and listed in §10.
>
> **History.**
> - Revision 1 (dossier digest `28986cd0…`): `REJECTED`, manual session `781e4c30`. Blockers:
>   - B1: excerpts without an inventory do not show the committee what was left out;
>   - B2: split reviews conflict with G5's single dossier and session.
>
>   Also M1–M5: net growth, code size, rules that are too absolute, simplicity for reviewers, token budgets.
> - Revision 2: corrections traced in §12. Q1–Q3 were endorsed by `781e4c30`.

## 1. Goal and scope

**Context.** Areopagus is a public repository at its governance stage; application code starts in Story B1. Its changes are planned and reviewed by an LLM expert committee. The committee receives `COMMITTEE_CONTEXT.md` and one dossier, has no tools and fetches nothing. In Story A3:
- one PR review dossier reached 2,568 lines, 91 % of them the full diff;
- each review round added requests;
- `CLAUDE.md` and `COMMITTEE_CONTEXT.md` grew.

Agents and reviewers both lean towards adding. This Story makes **simplicity an acceptance criterion shared by the developer, the reviewer and the owner**: smaller code, smaller documents, smaller dossiers, with growth visible and justified.

**In scope.**
- **`CLAUDE.md`**:
  - a "Simplicity" section that starts from net growth (§3.3.1);
  - the ADR summary and "Critical patterns" merged into "Rules from the ADRs", with no rule lost;
  - the 14 steps replaced by the points that must never be missed;
  - the target-architecture tree moved to the design document;
  - outdated status lines corrected.
- **`documentation/process/STORY_WORKFLOW.md`**:
  - the 14 steps, now their only source, with `/simplify` at step 8;
  - "Size and evidence" (§3.3.2), the only place where the policy is written.
- **`documentation/templates/TEMPLATE_pr_review_dossier.md`**: a change inventory, a maintenance delta, critical excerpts and a differential header.
- **`.claude/skills/committee-review/SKILL.md`**: a size measure, and the inventory checked against `git diff --numstat`.
- **`documentation/process/COMMITTEE_CONTEXT.md` v9**: "Simplicity is a review criterion" (§3.3.3) and evidence sufficiency.
- **`documentation/process/CLAUDE_CODE_SESSIONS.md`**: a B1 obligation for the Ruff complexity rules.
- **`documentation/design/areopagus.md` §1**: it receives the module tree.

**Exit.**
- The plan and the PR are `PASSED`.
- Every rule is written once.
- The permanent context does not grow: `CLAUDE.md` and `COMMITTEE_CONTEXT.md`, measured before and after (§3.3.4).
- The PR's own dossier meets the policy.

**Out of scope.**
- Application code.
- `scripts/guardrails.py` and G1–G6.
- A CI size check.
- A new ADR.
- A complexity registry, reporting tool or dependency.
- ADR activation (ADRs remain `draft`, owner decision of 2026-12-23).
- `TEMPLATE_plan_dossier.md`.

**Carried obligations.** None for this Story.

## 2. Verified facts

**Confirmed (2026-12-23):**
1. Ruff 0.17.8 (`ruff rule`):
   - `C901` is `complex-structure` (mccabe, `lint.mccabe.max-complexity`);
   - `PLR0912` is `too-many-branches`, 12 by default;
   - `PLR0915` is `too-many-statements`, 50 by default.
2. `/simplify` is an available Claude Code skill. It reviews changed code for reuse, simplification and efficiency, and applies fixes; it covers quality only.
3. Measured on `main` `262e997`. Tokens are estimated as UTF-8 characters divided by 4.

| File | Lines | Est. tokens |
|---|---|---|
| `CLAUDE.md` | 130 | 2,937 |
| the same, with the prepared patch alone | 152 | 2,983 |
| `COMMITTEE_CONTEXT.md` | 214 | 6,954 |
| `STORY_WORKFLOW.md` | 87 | 1,720 |
| `.claude/skills/committee-review/SKILL.md` | 65 | 994 |
| `TEMPLATE_pr_review_dossier.md` | 54 | 415 |
| `documentation/design/areopagus.md` | 542 | 11,326 |
| Largest ADR (A0014) | 75 | — |

   The patch alone makes `CLAUDE.md` grow, so §3.3.4 compensates for it.
4. `STORY_WORKFLOW.md` line 5 says that the 14 steps are listed in `CLAUDE.md`.
5. `A0012` invariant 3: the owner checks that the session "covers that diff". Invariant 4: dossiers are self-contained and public. G5 binds one evidence block, so one session and one dossier, to the PR head.

**Assumed:** Ruff's default mccabe threshold is not printed by `ruff rule`. The B1 plan states and verifies the three thresholds.

## 3. Approach

### 3.1 Order of work on `docs/cvn-n017-ea-s04-simplicity-review-size`

1. Apply the prepared patch, then the changes of §3.3.1 and §3.3.4 to `CLAUDE.md`.
2. Write the policy in `STORY_WORKFLOW.md`, then the template, the skill and `COMMITTEE_CONTEXT.md` v9.
3. Run the local checks and record the before/after table. Then the PR, its `pr_review` dossier under the new policy, the committee review and the CodeRabbit rounds.

### 3.2 File list

| File | Content |
|---|---|
| `CLAUDE.md` | "Simplicity", "Rules from the ADRs", short Story process, module tree removed, status lines corrected |
| `documentation/process/STORY_WORKFLOW.md` | The 14 steps; "Size and evidence" |
| `documentation/templates/TEMPLATE_pr_review_dossier.md` | Inventory, maintenance delta, excerpts, differential header |
| `.claude/skills/committee-review/SKILL.md` | Size measure; inventory against `git diff --numstat` |
| `documentation/process/COMMITTEE_CONTEXT.md` | v9: §3.3.3, compensated by removals (§3.3.4) |
| `documentation/process/CLAUDE_CODE_SESSIONS.md` | B1: `C901`, `PLR0912`, `PLR0915`, thresholds in the B1 plan |
| `documentation/design/areopagus.md` | §1: the module tree, moved from `CLAUDE.md` |
| `documentation/stories/CVN-N017-EA-S04.md` | The Story file |

### 3.3 Design details

#### 3.3.1 "Simplicity" in `CLAUDE.md`, as it will read

```markdown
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
```

The merged "Rules from the ADRs" keeps one line per ADR rule, under five headings: Trust and privacy, Model and engine, Observability, Storage, deployment and dependencies, Governance. The PR maps every old line to its new place (R1).

#### 3.3.2 "Size and evidence" in `STORY_WORKFLOW.md`, as it will read

```markdown
## Size and evidence

The committee has no tools and fetches nothing: a dossier holds every element its decision needs (A0012 invariant 4), and is as short as that allows. Sizes are soft; above a limit the dossier says why. Tokens are estimated as UTF-8 characters divided by 4; `COMMITTEE_CONTEXT.md` is counted separately.

| Document | Target lines | Soft limit | Token budget |
|---|---|---|---|
| `plan_review` dossier | 150–350 | 500 | 5,000 |
| `pr_review` dossier | 200–350 | 400 | 6,000 |
| `pr_review` of a critical control (authentication, egress, observability, verdict rule, spend, guardrails) | 300–500 | 600 | 9,000 |
| Differential revision (revision 2 and later) | 100–250 | 350 | 4,000 |
| `COMMITTEE_CONTEXT.md` | 150–200 | 250 | 5,000 |
| `CLAUDE.md` | 80–120 | 150 | 3,000 |
| An ADR | 50–120 | 200 | — |
| The design document | 200–400 | 600 | — |

Every `pr_review` dossier contains:
- **A change inventory**: every changed file, with `+/−` lines, risk (critical, control, low) and its evidence (an excerpt id, test ids or a one-line reason). A removed control, assertion or validation is flagged in its row. The owner checks the inventory against `git diff --numstat <base> <head>` before merging.
- **A maintenance delta**: `production +a/−b | tests +c/−d | docs +e/−f | files +g/−h | dependencies +i/−j`. It is informative: growth must be visible and justified, not negative.
- **Critical excerpts** with path and line range, sufficient for every affected invariant, and positive and negative test evidence. The full diff is identified, not embedded: the `git diff` command and the SHA-256 of its output.

From revision 2, a review is differential by default. It gives:
- the previous sessions and verdicts, and the previous dossier digest and reviewed head;
- each earlier finding with its treatment;
- the inventory and excerpts of the changes since then;
- the non-regression evidence.

Accepted findings are inherited only for unchanged content and assumptions. A change of architecture, or of a sensitive path outside the corrections, calls for a full review.

A PR has one authoritative dossier, one committee session and one verdict (G5). If a change cannot be reviewed as a coherent whole, split the implementation into PRs that can be reviewed on their own. Exceeding a soft limit is allowed when justified.

The reviewed content may be named by its git tree before it is committed. The commit that carries it must have that tree (`git rev-parse <commit>^{tree}`), and the dossier is then committed alone.
```

#### 3.3.3 `COMMITTEE_CONTEXT.md` v9, §3 "Every dossier": added text

```markdown
- **Evidence sufficiency.** The change inventory declares every changed file; each sensitive change is covered by an excerpt or a stated reason; removed controls are flagged. If the evidence does not establish a required invariant, return `INCONCLUSIVE`; never assume it holds. An earlier acceptance holds only for content the diff leaves unchanged.
- **Simplicity is a review criterion.** Every requested addition addresses a concrete failure, an explicit requirement or an applicable invariant. Prefer removing or simplifying an existing mechanism to adding one. A blocker names a concrete defect or a violated requirement. Do not ask for speculative extensibility, redundant tests, extra documentation or defensive layers without a demonstrated need; an existing control that covers a risk is enough. An optional recommendation does not become mandatory by repetition. A review may end with no recommendation.
```

#### 3.3.4 No net growth of the permanent context

- **`CLAUDE.md`**: the target-architecture tree (30 lines) moves to the design document §1, where the architecture lives. `CLAUDE.md` keeps the engine line and a pointer. Targets after S04: at most 125 lines and fewer estimated tokens than the 2,937 of today.
- **`COMMITTEE_CONTEXT.md`**: v9 adds §3.3.3 and removes as much. The removals are text that restates `policy.toml` lists or other rows of the same file, for example the G5 path list repeated in §1. Target: at most 214 lines and 6,954 estimated tokens. The gap to its 5,000-token budget is question Q4.
- **The template and the skill** point to "Size and evidence" and restate none of it.
- **The PR records the table below:**

| File | Lines before → after | Tokens before → after |
|---|---|---|
| (each file of §3.2) | | |
| Total | | |

## 4. ADR check

- **New or changed ADRs**: none.
- **ADRs that apply**:
  - **A0012 invariant 4**: dossiers stay self-contained, because the inventory shows what is left out and the excerpts cover every invariant.
  - **A0012 invariant 3**: one session per PR (G5 unchanged). "Covers that diff" is met by the full inventory, checked by the owner against `git diff --numstat`, the excerpts and differential inheritance.
  - **A0010**: the 14 steps are unchanged; they move.
  - **A0001 invariant 5**: parameters stay out of the ADRs.
  - **A0009**: nothing private.

## 5. Dependencies

None. The Ruff rules are a B1 obligation.

## 6. Risks and rollback

| # | Risk | Mitigation |
|---|---|---|
| R1 | A rule is lost while `CLAUDE.md` is shortened | The PR maps every old line of "ADRs (summary)" and "Critical patterns" to its new place |
| R2 | Chosen excerpts hide a defect | A full inventory checked by the owner against `git diff --numstat`; flagged removals; `INCONCLUSIVE` on insufficient evidence |
| R3 | Differential inheritance accepts a broken assumption | Inheritance only for unchanged content; a full review on an architecture or out-of-scope sensitive change |
| R4 | Simplicity is read as permission to cut controls | "The ADRs win" and "Never traded for brevity" |
| R5 | Line limits push towards longer lines | Token budgets next to the line targets |
| R6 | S04 itself inflates governance | §3.3.4: no net growth of the permanent context, measured in the PR; no new ADR, tool or registry |

**Rollback.** Revert the PR; nothing depends on these files.

## 7. Test plan

1. `pre-commit run --all-files`, `make policy-render`, the hygiene checks and the script tests pass.
2. One-shot proofs, recorded in the PR:
   - the rule mapping of R1;
   - `grep`: no file says that the 14 steps are in `CLAUDE.md`, and no rule of §3.3.2 is restated elsewhere;
   - the before/after table of §3.3.4, within its targets;
   - the PR's own dossier within its targets, with an inventory that matches `git diff --numstat`.

No test calls the real model API or needs a real key.

## 8. Success criteria

- The rules of §3.3 are in place, each written once.
- No `CLAUDE.md` rule is lost.
- The permanent context does not grow.
- The PR dossier meets the policy.

**Sensitive paths**: yes, `CLAUDE.md` and `COMMITTEE_CONTEXT.md` (`.claude/skills/` is not sensitive in `policy.toml`). A committee `pr_review` and the evidence block are needed (G5).

## 9. Questions for the owner

| # | Question | Recommendation |
|---|---|---|
| Q1 | The size targets and token budgets of §3.3.2 | As written. The lines were endorsed by `781e4c30`; the tokens are its proposal, to recalibrate after the first application Stories |
| Q2 | Binding the reviewed content by its git tree before commit | Yes (endorsed by `781e4c30`), with the tree equality checked at commit |
| Q3 | A CI size check | No (endorsed by `781e4c30`) |
| Q4 | `COMMITTEE_CONTEXT.md` is at 6,954 estimated tokens against a 5,000 budget. Reduce it in S04, or in a later Story? | Later. S04 holds it at no net growth; a dedicated reduction needs its own review of what each row protects |

## 10. Departures

| # | Departure | Where |
|---|---|---|
| D1 | `pr_review` dossiers no longer embed the full diff by default; an inventory and excerpts replace it | §3.3.2 |

## 11. Question for the committee

1. Does the change inventory, checked by the owner against `git diff --numstat`, close B1 of `781e4c30` while keeping dossiers short?
2. Does "one dossier, one session, one verdict per PR; split the PR, not the review" close B2?
3. Do §3.3.1 (net growth, softened rules, size thresholds), §3.3.2 (token budgets), §3.3.3 (simplicity for reviewers) and §3.3.4 (no net growth) answer M1–M5?

## 12. Traceability of session `781e4c30`

| Finding | Correction |
|---|---|
| B1 | Change inventory with flagged removals, checked against `git diff --numstat`; `INCONCLUSIVE` on insufficient evidence (§3.3.2, §3.3.3) |
| B2 | Split reviews removed; split PRs instead (§3.3.2) |
| M1 | "Minimise the total maintained surface" opens "Simplicity"; maintenance delta in every PR dossier (§3.3.1, §3.3.2) |
| M2 | Code size thresholds in "Simplicity" (function 50, module 400, test file 500); document limits in the size table; never a reason to split artificially (§3.3.1, §3.3.2) |
| M3 | Single-implementation abstractions allowed at an architectural boundary or a demonstrated test need; classes may carry invariants; "consider" factoring at the third; each test a distinct proof; obsolete code removed in the change, and only independent refactorings in their own PR (§3.3.1) |
| M4 | "Simplicity is a review criterion" in `COMMITTEE_CONTEXT.md` (§3.3.3) |
| M5 | Token budgets next to the line targets (§3.3.2) |
| §4 | No net growth of the permanent context, measured before and after; no new ADR, tool or registry (§3.3.4) |

---

## Verdict

**Verdict**: `PASSED` · **Date**: 2026-12-23 · **Committee session**: `1b14d77c` · **Meeting**: not recorded

**Blockers**: None. B1, B2 and M1–M5 of session `781e4c30` are closed. The measured sizes after the change and the preservation of the existing rules are checked at the PR review.

Sessions: `781e4c30` (revision 1, `REJECTED`), `1b14d77c` (revision 2, `PASSED`), both manual.

**Owner decision**: Q1–Q4 endorsed by the review. No net growth of the permanent context in S04. The reduction of `COMMITTEE_CONTEXT.md` to its token budget is deferred to a later Story, before paid committee calls become general.

**Waiver**: None.
