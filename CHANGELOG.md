# Changelog

All notable changes to this project are documented in this file.
The format is based on Keep a Changelog 1.1.0.

## [Unreleased]

### Added

- Governance layer of the repository (Story `CVN-N017-EA-S01`); no application code, no runtime dependency, no infrastructure.
- ADRs A0001–A0017 and their index under `documentation/adr/`.
- PR guardrails G1–G6, declared in `.github/guardrails/policy.toml` and evaluated by `scripts/guardrails.py`, with the `committee_review` evidence block for sensitive paths.
- CI: `repo-hygiene` (pinned Actions, no publish permission, ADR index, script tests, policy render, secret scan, private files, dependency-pin check) and a Python `qa` job, skipped visibly until `pyproject.toml` or `src/` exists.
- Pre-commit hooks: forbidden local files, forbidden strings (fails closed), secret detection, `lint` and `typecheck`.
- Python 3.14.11 pin (`.python-version`), devcontainer pinned by digest, `uv` 0.14.0 installed by hash.
- Claude Code settings (deny rules for `local/`, merge, push to `main` and ruleset calls) and the skills `committee-review`, `create-story`, `story-advance`, `cr-round`.
- Process documents (`STORY_WORKFLOW`, `GITHUB_SETUP`, `SKILL_AUTHORING_STANDARD`, `GOVERNANCE_TOOLING`, `CLAUDE_CODE_SESSIONS`, `COMMITTEE_CONTEXT`), dossier, ADR, Story and Epic templates.
- `CLAUDE.md`, `SECURITY.md`, `README.md`, `LICENSE` (MIT), `observability/README.md`.
