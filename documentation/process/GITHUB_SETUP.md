# GitHub setup

The **target configuration** of the repository's GitHub settings, applied by the owner after the PR of Story A2 (`CVN-N017-EA-S02`) merges. This file says what the settings must be; it never records that they are applied. The evidence of application (pre-change capture, applied and observed values, proofs) is recorded in a comment on the Story's issue, sanitised as below, never in this file. A departure of the applied configuration from this target is corrected by a PR that changes this file, decided by the owner.

The agent never changes these settings: `.claude/settings.json` denies it `gh api` calls on rulesets and branch protection.

## Identity model

The coding agent opens pull requests under the **owner's GitHub identity** (owner decision, 2026-12-22). The author of a pull request cannot approve it, so a required approval or a required code-owner review would block every PR. Therefore:

- required status checks, not required approvals;
- **no required `CODEOWNERS` approval**, and no `CODEOWNERS` file;
- merge is **manual, by the owner**, after checking the committee sessions (A0012 invariant 3);
- the agent never merges and never pushes to `main` (A0010 invariant 5), enforced by the deny rules of `.claude/settings.json` (`gh pr merge`, `git push` to `main`, ruleset and branch-protection calls). These rules match command text only (R9); the owner's merge remains the control.

## Merge settings

- **Squash merge only**; merge commits and rebase merges disabled.
- Default squash commit message: the PR title and body.
- Delete head branches after merge.
- Auto-merge disabled.

## Ruleset on `main`

One repository ruleset named `main`, targeting the default branch, enforcement **Active**. Repository rulesets are available on public repositories with GitHub Free (A2 plan, fact 9).

- restrict deletions; block force pushes;
- require a pull request before merging, with **0** required approvals;
- require status checks to pass, each with source **GitHub Actions**, and **branches up to date before merging** (strict mode):
  - `guardrails` (`.github/workflows/pr-workflow-guardrails.yml`),
  - `repo-hygiene` (`.github/workflows/ci.yml`),
  - `qa` (`.github/workflows/ci.yml`);
- require linear history;
- **bypass list: empty**. No one bypasses the ruleset in normal operation. The owner keeps the administrative power to edit or disable the ruleset; that power is the reason break-glass is recorded.

**Strict mode and evidence.** A PR behind `main` must be updated before merge. The update moves the head, so a `committee_review` evidence block bound to the previous head no longer validates (G5) and the `pr_review` is run again. Update the branch from `main` before requesting the `pr_review`.

Paths and guardrail rules are defined only in `.github/guardrails/policy.toml`.

## Applicable and candidate policy

The job `guardrails` runs `scripts/guardrails_gate.py`:

- **applicable**: the evaluator and policy of the PR's base commit (`github.event.pull_request.base.sha`);
- **candidate**: the evaluator and policy of the PR's head commit (`github.event.pull_request.head.sha`);
- each extracted from its own commit with `git archive`; the synthetic merge commit (`GITHUB_SHA`) is never used as either;
- each called only with the interface of A1's evaluator (`--policy`, `--repo`, and `PR_TITLE`, `PR_BODY`, `PR_LABELS`, `BASE_SHA`, `HEAD_SHA`). Changing that interface takes two PRs: one adds the new interface and keeps the old, the next uses it;
- each with a timeout (`GUARDRAILS_TIMEOUT`, 120 s initially);
- the gate passes only if both evaluations pass; a failure, a crash, a timeout, a missing evaluator or policy is a failure.

The committee evidence is bound to the head SHA. The `qa` job may test the synthetic merge commit.

## Residual R10 and the owner checklist

A ruleset on a personal-account repository cannot require a workflow from the default branch: "Require workflows to pass" is an organization or enterprise rule (A2 plan, fact 1, checked 2026-12-23 against <https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets>). With `pull_request`, the workflow file comes from the PR, so a PR can still change the workflow that judges it. R10 is accepted as a residual risk (`SECURITY.md`).

Mitigation: `.github/` and `scripts/` are `sensitive` (G5 committee review), the checks are pinned to GitHub Actions, and the owner applies this checklist before merging a PR that changes `.github/workflows/`, `.github/actions/`, `.github/guardrails/`, `scripts/guardrails.py`, `scripts/guardrails_gate.py`, `scripts/hygiene.py`, `scripts/check_pins.py`, `scripts/gov.sh` or `scripts/gov_probe.py`:

- [ ] the log of the job `guardrails` shows `evaluation=applicable sha=<the PR's base SHA> outcome=PASS` and `evaluation=candidate sha=<the PR's head SHA> outcome=PASS`;
- [ ] the workflow diff neither removes nor weakens the gate step, its conditions or its trigger types;
- [ ] the three required checks are still reported by GitHub Actions under their names;
- [ ] the committee `pr_review` evidence block matches the current head.

The same checklist is in `.github/PULL_REQUEST_TEMPLATE.md`.

## Break-glass

Only when a broken required check blocks its own fix:

1. The owner adds the repository admin role to the bypass list, mode **For pull requests only** (no direct push).
2. The owner merges the fix PR; the bypass is recorded in the PR and the audit log.
3. The owner removes the bypass entry immediately after the merge; the bypass list is empty again.
4. Within one working day, a `chore(break-glass)` PR records the date, the reason, the bypassed checks, the merged commit and the ruleset history showing the entry added and removed, and goes through the normal guardrails.

It is the only exception to A0010 invariant 3 and A0012 invariants 2–3.

## Security features

- **Private vulnerability reporting**: on (see `SECURITY.md`).
- **Dependabot alerts**: on.
- **Dependabot security updates and version updates**: off; no `dependabot.yml`; no automatic update PRs (A0006). Dependencies change only through a reviewed PR with a `## Dependencies` section (G6).
- **Secret scanning**: on. **Push protection** at repository level: on if the settings page offers it; otherwise the user-level push protection remains and the gap is recorded in the evidence and in `SECURITY.md`.

## Other settings

- Workflow permissions: read-only `GITHUB_TOKEN` by default; workflows declare their own minimal `permissions:`; no `pull_request_target`.
- No GitHub Actions secret and no environment (A0011 invariant 2).
- CodeRabbit installed with **Only select repositories**, this repository included; never **All repositories**, which would also grant every future repository. Other repositories of the owner may be selected; the public evidence does not name them. Configured by `.coderabbit.yaml`; advisory, never a required check. Owner decision, 2026-12-23, under the stop rule of the A2 plan (§2).
- Issues on; each Story has an issue with its Story id in the title (A0011 invariant 6).

## Applying the target (owner)

1. **Capture before any change**: for every row below, record the current value.
2. Apply the target values.
3. Record the observed value of every row.
4. Run the post-settings proofs (A2 plan, T15) on a scratch PR that is not merged.

| Setting | Before | Target | Observed |
|---|---|---|---|
| Rulesets on this repository | | Ruleset `main` active as above | |
| Merge methods, branch deletion, auto-merge | | Squash only, delete head branches, auto-merge off | |
| Actions workflow permissions | | Read-only; Actions may not create or approve PRs | |
| Dependabot | | Alerts on; security updates off | |
| Secret scanning, push protection | | On; push protection on if offered | |
| CodeRabbit | | App installed with "Only select repositories", this repository included; never "All repositories" | |

**Evidence published in the public issue** is limited to what proves compliance: ruleset name and id, the normative values of the table, test results and links to public runs. Raw configuration exports and detailed operational output are kept privately by the owner when they contain owner, integration or infrastructure metadata. The tracker receives identifiers and links only (A0011).

## Rollback

In this order:

1. **Settings** (owner): **disable** the A2 ruleset (do not delete it); restore the captured values of merge methods, Actions permissions and Dependabot. Never remove a ruleset or a security control that existed before A2; secret scanning and push protection stay on.
2. **CodeRabbit** (owner): remove this repository from the app's access. Uninstall the app only when no other selected repository should keep CodeRabbit: uninstalling removes it from every repository of the installation.
3. **Repository**: a revert PR of the A2 squash commit, after step 1, so that a broken gate cannot block its own revert.
4. **Governance wiring** (owner): delete `.governance.mk`; the targets refuse again with `event=gov_refused reason=no_governance_mk`.
5. **Tracker**: the Story back to In progress, with the reason.
