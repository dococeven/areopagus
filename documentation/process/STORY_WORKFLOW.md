# Story workflow

Areopagus is built Story by Story (A0010). Stories live in the tracker project `areopagus` and are referenced in this repository by identifier only (A0011). Story ids have the form `CVN-N<nnn>-E<x>-S<nn>` and are assigned by the owner.

The 14 steps of a Story are listed in `CLAUDE.md`; this document defines the states, the plan dossier rules and the verdict and waiver formats.

## Rules

- **One Story in progress at a time** (A0010 invariant 4): a Story enters `In progress` only when no other Story is `In progress`.
- **State changes go through the governance tooling** (`/story-advance`), each with its verdict and evidence (A0011 invariant 3). A committee session is logged as a meeting before the Story changes state (A0012 invariant 6).
- **The agent never merges, never pushes to `main`, never writes a waiver.** The owner merges and decides.
- A PR labelled `docs`, `chore` or `trivial` may have no Story (G1, G2). The labels exempt nothing else: G3–G6 still apply.

## States

| # | State | Meaning | Entry criteria | Exit criteria |
|---|---|---|---|---|
| 1 | `New` | The Story exists | Story created in the tracker under its Epic; GitHub issue with the Story id in its title | Branch created; plan dossier started |
| 2 | `Planned` | The plan dossier is being written | Branch `<type>/<story-id-lowercase>-<slug>` exists; `make obs-check` passed | Dossier complete per the rules below; question for the committee written |
| 3 | `Plan in review` | The committee reviews the plan | `plan_review` session started with `COMMITTEE_CONTEXT.md` ahead of the dossier | Verdict block written and session logged as a meeting. `PASSED` or an owner waiver → `Ready`; otherwise → `Planned` |
| 4 | `Ready` | Implementation is allowed | Verdict `PASSED`, or `REJECTED`/`INCONCLUSIVE` with a complete owner waiver | No other Story `In progress` |
| 5 | `In progress` | Implementation on the branch | The only Story in progress | PR opened; local checks green |
| 6 | `In review` | The PR is reviewed | PR open with title, `Story:` line and issue link (G1, G2) | Guardrails and CI green; evidence block valid if a sensitive path changed (G5); CodeRabbit rounds closed; owner squash-merges |
| 7 | `Done` | Merged into `main` | Owner merge | Every session of the Story logged as a meeting; obligations for later Stories carried into them; issue closed |
| 8 | `Closed` | Nothing left to do | Exit criteria of `Done` met | — |

A change of scope during `In progress` or `In review` that departs from the plan returns the Story to `Planned` with an amended dossier.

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

From A2, if a broken guardrail blocks its own fix, the owner alone may bypass the ruleset for that one merge, followed within one working day by a `chore(break-glass)` PR recording the reason and the bypassed checks. See `GITHUB_SETUP.md`.
