# Story workflow

Areopagus is built Story by Story (A0010). Stories live in the tracker project `areopagus` and are referenced in this repository by identifier only (A0011). Story ids have the form `CVN-N<nnn>-E<x>-S<nn>` and are assigned by the owner.

This document defines the 14 steps of a Story, the states, the plan dossier rules and the verdict and waiver formats. `CLAUDE.md` only repeats the points that must never be missed.

## Rules

- **One Story in progress at a time** (A0010 invariant 4). Operational precision of this workflow: "in progress" covers the states `In progress`, `Developed`, `In testing` and `Tested`; a Story enters `In progress` only when no other Story is in one of them.
- **State changes go through the governance tooling** (`/story-advance`), each with its verdict and evidence (A0011 invariant 3). A committee session is logged as a meeting before the Story changes state (A0012 invariant 6).
- **The agent never merges, never pushes to `main`, never writes a waiver.** The owner merges and decides.
- A PR labelled `docs`, `chore` or `trivial` may have no Story (G1, G2). The labels exempt nothing else: G3–G6 still apply.

## The 14 steps

1. **Story creation** — the Story exists in the tracker and has a GitHub issue with its id in the title (`/create-story`).
2. **Start** — branch `<type>/<story-id-lowercase>-<slug>` from `main`; `make obs-check`; read the Story, its carried obligations (`documentation/process/CLAUDE_CODE_SESSIONS.md`) and the ADRs it touches.
3. **Plan dossier** — from `documentation/templates/TEMPLATE_plan_dossier.md`, under `documentation/reviews/`; verified facts with links and dates; departures marked.
4. **Committee plan review** — `/committee-review` with `review_type: plan_review`; `COMMITTEE_CONTEXT.md` goes ahead of the dossier.
5. **Verdict** — the verdict block is written with the session id and meeting number. `REJECTED` or `INCONCLUSIVE`: revise and re-run, or the owner writes a waiver. The agent never writes a waiver.
6. **In progress** — the Story moves to `In progress` (`/story-advance`), only if no other Story is in progress.
7. **Implementation** — on the branch, within the plan; a departure goes back to the committee.
8. **Local checks** — once code exists, `/simplify` on the diff first, then `pre-commit run --all-files`, `make lint typecheck test`, `make policy-render`, the forbidden-strings check.
9. **Pull request** — title `type(STORY-ID): summary`; body with `Story: <id>`, `Closes #<n>` or `Refs #<n>`, `## Dependencies` when manifests change; the PR template.
10. **Guardrails and CI** — all required checks (`guardrails` G1–G6, `repo-hygiene`, `qa`) pass, except an expected G5 failure while committee evidence is pending.
11. **Committee PR review** — if a `sensitive` path changed: `/committee-review` with `review_type: pr_review`; obtain the verdict, put the `committee_review` evidence block in the PR body and check that G5 passes.
12. **CodeRabbit rounds** — `/cr-round`; any change after the reviewed head (other than the dossier's verdict block) invalidates the evidence: back to step 11.
13. **Owner merge** — the owner checks that every required check is green, the evidence is current and the committee sessions are valid, then squash-merges. The agent never merges.
14. **Meeting logging and close** — every session of the Story is logged as a meeting; obligations for later Stories are carried; the post-merge actions and acceptance criteria are done; the Story moves to `Closed` (see "States").

`/simplify` runs before the PR because any change after the reviewed head invalidates the evidence (step 12). It must not change behaviour, public interfaces or tests of ADR invariants, nor go beyond the plan.

## States

The tracker's Story workflow: eight main states (A0010's "eight states") and three exception states. The state list used before A2 (New, Planned, Plan in review, Ready, In progress, In review, Done, Closed) differed from the tracker's and is replaced by it. Transitions follow the main path in order.

| # | State | Entered when | Leaves when |
|---|---|---|---|
| 1 | `New` | Story created in the tracker under its Epic; GitHub issue with the Story id in its title | Branch `<type>/<story-id-lowercase>-<slug>` created; `make obs-check` passed |
| 2 | `In specification` | Plan dossier being written or revised; also after a plan verdict `REJECTED` or `INCONCLUSIVE` | Verdict block written and session logged as a meeting, with `PASSED` or an owner waiver |
| 3 | `Specified` | Plan verdict `PASSED`, or `REJECTED`/`INCONCLUSIVE` with a complete owner waiver | No other Story in progress (rule above) |
| 4 | `In progress` | Implementation on the branch has started; also after a PR review `REJECTED` that needs a correction | Implementation complete, local checks green, PR open |
| 5 | `Developed` | Implementation complete, local checks green, PR open with title, `Story:` line and issue link (G1, G2) | Reviews started |
| 6 | `In testing` | PR under review: committee `pr_review` when a sensitive path changed, CodeRabbit rounds, owner checklist for control files; a PR review `INCONCLUSIVE` that needs evidence keeps the Story here | Review accepted |
| 7 | `Tested` | Review accepted, evidence block matches the head (G5), required checks green; ready for the owner's merge | Owner squash-merges, then the post-merge actions are done |
| 8 | `Closed` | Merged by the owner **and** every post-merge action of the plan done, every acceptance criterion met, and the evidence recorded: every session of the Story logged as a meeting, obligations for later Stories carried, issue closed | — |
| — | `On hold` | Work suspended by an owner decision, reason recorded | Returns to the state it left |
| — | `Test failed` | An **unexpected** failure of a required check, a post-merge proof or an acceptance criterion after `Developed`. An outstanding committee review, an expected missing-evidence failure (G5 red until the `pr_review`) or a planned negative test does not trigger it | Returns to `In progress` |
| — | `Rejected` | The owner abandons the Story, reason recorded | — |

A committee verdict never rejects a Story:

| Event | Transition |
|---|---|
| Plan `REJECTED` or `INCONCLUSIVE` | `In specification` (revise and re-run, or owner waiver) |
| PR review `REJECTED` needing a correction | `In progress` |
| PR review `INCONCLUSIVE` needing evidence | Stays `In testing` |
| Unexpected technical failure | `Test failed` |
| Abandonment decided by the owner | `Rejected` |

A change of scope during `In progress` through `Tested` that departs from the plan returns the Story to `In specification` with an amended dossier.

## Plan dossier

- From `documentation/templates/TEMPLATE_plan_dossier.md`, saved as `documentation/reviews/YYYY-MM-DD-<STORY-ID>-<slug>.md`.
- **Self-contained and public** (A0012 invariant 4): nothing that may not be sent to an external model provider; no host, cluster, registry, key, real prompt or personal data; no content of another repository.
- **Verified facts** cite a link and the date checked, with exact versions. LangChain, LangGraph and provider behaviour is verified for the pinned version, in both the provider's and LangChain's documentation (A0002 invariant 5). A fact from memory is a finding.
- **Departures** from the framing dossier or an ADR are marked `[DEPARTURE Dn]` and listed. An unmarked departure is a blocker.
- States the ADRs it adds or changes, the dependencies it moves, the risks and rollback, the test plan with negative and positive controls, and whether the PR will touch a `sensitive` path (then a `pr_review` is required at PR time).
- Includes the Story's carried obligations (`CLAUDE_CODE_SESSIONS.md`) as acceptance criteria.
- Ends with the verdict block. Nothing after it, and no line `## Verdict` anywhere else in the dossier.
- A revision gets a new revision number in the header and a history line; a revision after a verdict re-runs the committee unless the owner decides otherwise in the verdict block.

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
- **A change inventory**: every changed file, with `+/−` lines, risk (critical, control, low) and its evidence (an excerpt id, test ids or a one-line reason). A removed control, assertion or validation is flagged in its row. The owner checks the inventory against `git diff --numstat` run with exactly the bounds and exclusions of the identified diff below, before merging.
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

## Verdict block

Written after each committee session, at the end of the dossier (A0012 invariant 1):

```markdown
## Verdict

**Verdict**: `PASSED` · **Date**: YYYY-MM-DD · **Committee session**: `<8 hex>` · **Meeting**: `meeting#<n>`

**Blockers**: <none, or the blocker ids and titles>

**Owner decision**: <the owner's decision>

**Waiver**: <empty unless the owner waives>
```

`Verdict` is one of `PASSED`, `REJECTED`, `INCONCLUSIVE`. `REJECTED` and `INCONCLUSIVE` block the next step until a re-run gives `PASSED` or the owner writes a waiver (A0012 invariant 2). G3 checks the verdict line of the plan of the PR's Story.

For a PR review dossier, the dossier text above `## Verdict` is digested into the evidence block (`dossier_sha256`); after the review, only the part below `## Verdict` may change (plan of A1, §3.3).

## Waiver

Only the owner writes a waiver, under the dossier's verdict block:

```markdown
**Waiver**: <YYYY-MM-DD> · <blocker ids or "INCONCLUSIVE"> · <reason>
```

It covers the named blockers of that dossier only and expires with the Story. G3 checks that it is complete; that the owner wrote it is checked by the owner at merge (R11).

## Break-glass

From A2, if a broken required check blocks its own fix, the owner adds a temporary admin bypass for pull requests only, merges the fix, removes the bypass, and records it within one working day in a `chore(break-glass)` PR. See `GITHUB_SETUP.md`.
