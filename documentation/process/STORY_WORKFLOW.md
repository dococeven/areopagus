# Story workflow

Areopagus is built Story by Story (A0010). Stories live in the tracker project `areopagus` and are referenced in this repository by identifier only (A0011). Story ids have the form `CVN-N<nnn>-E<x>-S<nn>` and are assigned by the owner.

The 14 steps of a Story are listed in `CLAUDE.md`; this document defines the states, the plan dossier rules and the verdict and waiver formats.

## Rules

- **One Story in progress at a time** (A0010 invariant 4). Operational precision of this workflow: "in progress" covers the states `In progress`, `Developed`, `In testing` and `Tested`; a Story enters `In progress` only when no other Story is in one of them.
- **State changes go through the governance tooling** (`/story-advance`), each with its verdict and evidence (A0011 invariant 3). A committee session is logged as a meeting before the Story changes state (A0012 invariant 6).
- **The agent never merges, never pushes to `main`, never writes a waiver.** The owner merges and decides.
- A PR labelled `docs`, `chore` or `trivial` may have no Story (G1, G2). The labels exempt nothing else: G3–G6 still apply.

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
