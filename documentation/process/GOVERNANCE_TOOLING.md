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
| Story state changes, with the verdict and evidence | `/story-advance` | States of `STORY_WORKFLOW.md`; refuses a second Story in progress (`In progress` through `Tested`) |
| Story creation under an Epic | `/create-story` | Returns the Story id |
| The governance observability probe (contract below) | `make obs-check` | Fails until the tooling meets the contract; that failure blocks the skills |

The tooling reads its own tracker credential from its own private location; the credential is never copied into this working tree, never exported in the agent's shell, never printed (A0011 invariant 4).

## Probe contract of `make obs-check`

`make obs-check` runs `scripts/gov.sh obs-check`, which runs `scripts/gov_probe.py` around the command `GOV_OBS_CHECK` (A2 plan §3.3.5 and §13 C3):

1. `gov_probe.py` generates the `probe_id` (a random UUID) and calls `GOV_OBS_CHECK [ARGS] --probe-id <uuid>` from `GOV_DIR`, under an outer timeout of 75 s (`GOV_OBS_TIMEOUT`).
2. The command emits one synthetic `governance_probe` event carrying that `probe_id`, with `service.name` = `areopagus-governance`, through the collector. `areopagus` stays the running service's name (A0013): a probe is never counted as the service's `heartbeat`.
3. The command queries Loki for that `probe_id` until found or until its own timeout of 60 s.
4. It exits 0 and prints `event=governance_probe result=found probe_id=<the same uuid>` only when the event was read back. Otherwise it exits non-zero with `result=not_found`, `result=export_failed` or `result=timeout`. An event accepted by the collector but not found in Loki is a failure.

`gov_probe.py` accepts success only with exit 0 **and** that exact line with the id it generated. A different id, a stale success line, a malformed id, a non-zero exit or a hung command is refused with `event=gov_refused capability=obs-check reason=<reason>`. There is no default success.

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

## Manual fallback

When `.governance.mk` is absent or a capability refuses:

1. The owner creates the Story in the tracker and gives the agent its id.
2. The owner or the agent opens the GitHub issue, titled with the Story id.
3. Committee reviews run from the owner's governance checkout with `COMMITTEE_CONTEXT.md` ahead of the dossier (plan of A1, R3); the owner gives the agent the session id and meeting number.
4. State changes are made by the owner in the tracker.

Once the owner has created `.governance.mk` (A2), `/create-story` and `/story-advance` replace these manual steps.

## Epic D

Epic D switches committee runs from the private tooling to Areopagus itself; this document is then revised.
