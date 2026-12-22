---
name: create-story
description: Creates an Areopagus Story in the tracker through the governance tooling, its GitHub issue, and its Story file with carried obligations. User-invoked only, as /create-story <epic> <title>.
disable-model-invocation: true
---

# create-story

Follows `documentation/process/SKILL_AUTHORING_STANDARD.md` and `documentation/process/STORY_WORKFLOW.md`. Identifiers only; never print a tracker address.

## Steps

1. Run `make obs-check`. If it fails, stop and report.
2. Check the inputs: an existing Epic (A–E) and a title. Ask for nothing else; never invent an id.
3. Create the Story under its Epic in tracker project `areopagus` with `make story-create ARGS="..."` (commands from `.governance.mk`). Without `.governance.mk` (before A2), stop and ask the owner for the Story id and `wp#` (interim steps in `GOVERNANCE_TOOLING.md`).
4. Open the GitHub issue: title `<STORY-ID> — <title>`, body with the goal and the acceptance criteria, no tracker link (`gh issue create`).
5. Write `documentation/stories/<STORY-ID>.md` from `documentation/templates/TEMPLATE_story.md`, state `New`, and copy the Story's list from "Carried obligations" in `documentation/process/CLAUDE_CODE_SESSIONS.md` into its acceptance criteria.
6. Report the Story id, `wp#<n>` and issue number. The Story file is committed on that Story's branch, not on `main`.
