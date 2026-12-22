# Governance tooling

Until Epic D, the Areopagus **process** depends on the owner's private governance tooling. The **code** never does: the running service has no tracker client, credential or address (A0011), and no committed file names the tooling or where it lives.

## Tracker

- Tracker: OpenProject, project **`areopagus`** (`OP_PROJECT ?= areopagus` in the `Makefile`).
- Stories belong to Epics A–E; ids `CVN-N<nnn>-E<x>-S<nn>`.
- Only identifiers appear in this repository: Story ids, `wp#<n>`, `meeting#<n>`, issue numbers. No tracker address, link or screenshot (A0011 invariant 1).

## What the tooling must provide

| Capability | Used by | Notes |
|---|---|---|
| Committee runs with this repository's `documentation/process/COMMITTEE_CONTEXT.md` ahead of the dossier, for `plan_review` and `pr_review` | `/committee-review` | Returns a verdict, an 8-hex session id, blockers and a cost. The session record stays private |
| Meeting logging of a committee session, linked to the Story | `/committee-review`, Story close | Returns the meeting number written in the verdict block |
| Story state changes, with the verdict and evidence | `/story-advance` | States of `STORY_WORKFLOW.md`; refuses a second Story `In progress` |
| Story creation under an Epic | `/create-story` | Returns the Story id |
| The observability check for service `areopagus` | `make obs-check` | Fails until the tooling provides it (R4); that failure is expected and blocks the skills |

The tooling reads its own tracker credential from its own private location; the credential is never copied into this working tree, never exported in the agent's shell, never printed (A0011 invariant 4).

## Location: `.governance.mk`

The `Makefile` includes an optional, **git-ignored** `.governance.mk` that sets where the tooling lives:

```make
# .governance.mk — private, never committed
GOV_DIR := /path/to/the/governance/tooling
# One command per capability, run from GOV_DIR by scripts/gov.sh
GOV_OBS_CHECK    := <command>
GOV_COMMITTEE    := <command>
GOV_STORY_CREATE := <command>
GOV_STORY_STATE  := <command>
GOV_MEETING      := <command>
```

- Created by the owner in Story A2 on each clone that may run governance targets.
- Without it, governance targets and `make obs-check` refuse loudly.
- The Makefile targets are `obs-check`, `committee`, `story-create`, `story-state` and `meeting` (arguments through `ARGS="..."`). `scripts/gov.sh` refuses with `event=gov_refused` and a reason when `GOV_DIR` or the capability's command is not set.
- Never print, commit or quote its value; refer to it as `$(GOV_DIR)`.

## Interim Story creation

Until A2 wires the tooling:

1. The owner creates the Story in the tracker and gives the agent its id.
2. The owner or the agent opens the GitHub issue, titled with the Story id.
3. Committee reviews run from the owner's governance checkout with `COMMITTEE_CONTEXT.md` ahead of the dossier (plan of A1, R3); the owner gives the agent the session id and meeting number.
4. State changes are made by the owner in the tracker.

From A2, `/create-story` and `/story-advance` replace these manual steps.

## Epic D

Epic D switches committee runs from the private tooling to Areopagus itself; this document is then revised.
