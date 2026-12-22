---
name: story-advance
description: Moves an Areopagus Story to its next state of STORY_WORKFLOW.md through the governance tooling, after checking the entry criteria. User-invoked only, as /story-advance <STORY-ID> <target state>.
disable-model-invocation: true
---

# story-advance

Follows `documentation/process/SKILL_AUTHORING_STANDARD.md`. States and criteria: `documentation/process/STORY_WORKFLOW.md` (`New`, `Planned`, `Plan in review`, `Ready`, `In progress`, `In review`, `Done`, `Closed`).

## Steps

1. Run `make obs-check`. If it fails, stop and report.
2. Read the Story's current state through the governance tooling. The target must be a transition allowed by `STORY_WORKFLOW.md`; otherwise stop.
3. Check the target's entry criteria and gather the evidence:
   - `Ready`: the plan's verdict block shows `PASSED`, or `REJECTED`/`INCONCLUSIVE` with a complete owner waiver; the session is logged as a meeting.
   - `In progress`: no other Story is `In progress`.
   - `In review`: the PR exists with its title, `Story:` line and issue link.
   - `Done`: the PR is merged by the owner (`gh pr view --json state,mergedAt`).
   - `Closed`: every session of the Story is logged as a meeting; carried obligations are in the later Stories; the issue is closed.
4. If a criterion fails, stop and say which.
5. Change the state with `make story-state ARGS="..."` (commands from `.governance.mk`), with the verdict or evidence as identifiers (session id, `meeting#<n>`, PR number). Before A2, ask the owner to change it.
6. Update the `State` line of `documentation/stories/<STORY-ID>.md` on the Story's branch while it is open, and report the new state.

Never merge, push to `main` or write a waiver to make a criterion pass.
