# GitHub setup

The repository settings applied by the owner in **Story A2**. Until A2, the guardrails and CI report on pull requests but are not required (plan of A1, R8). The agent never changes these settings: `.claude/settings.json` denies it `gh api` calls on rulesets and branch protection.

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

One repository ruleset targeting the default branch:

- restrict deletions; block force pushes;
- require a pull request before merging, with **0** required approvals;
- require status checks to pass, branch up to date before merging:
  - `guardrails` (`.github/workflows/pr-workflow-guardrails.yml`),
  - `repo-hygiene` (`.github/workflows/ci.yml`),
  - `qa` (`.github/workflows/ci.yml`);
- require linear history;
- bypass list: the owner only, for break-glass (below).

Paths and guardrail rules are defined only in `.github/guardrails/policy.toml`.

## Applicable and candidate policy

From A2 the guardrail workflow checks out the base branch's `.github/guardrails/` and `scripts/` and evaluates the PR with that **applicable** policy, and also runs the PR's **candidate** policy and its tests. A2 records a differential test: a candidate policy that drops a G5 obligation, on a PR without an evidence block; the candidate accepts it, the applicable policy refuses it, and the check blocks (plan of A1, §12 row 13).

## Open point to verify in A2 (R10)

With `pull_request`, the workflow file comes from the PR itself, so a PR can still edit the workflow that judges it. **A2 checks whether a repository ruleset can require the guardrail workflow to run from the default branch.** Record the result here:

- if yes: configure it and remove residual R10 from `SECURITY.md`;
- if no: R10 stays; a PR that edits `.github/workflows/` is caught by its G5 committee review and the owner's merge.

## Break-glass

Only when a broken guardrail blocks its own fix:

1. The owner, and only the owner, bypasses the ruleset for that one merge.
2. Within one working day, a `chore(break-glass)` PR records the reason, the bypassed checks and the merged commit, and goes through the normal guardrails.
3. It is the only exception to A0010 invariant 3 and A0012 invariants 2–3.

## Security features

- **Private vulnerability reporting**: on (see `SECURITY.md`).
- **Dependabot alerts**: on.
- **Dependabot security updates and version updates**: off; no automatic update PRs (A0006). Dependencies change only through a reviewed PR with a `## Dependencies` section (G6).
- **Secret scanning**: on. **Push protection**: on.

## Other settings

- Workflow permissions: read-only `GITHUB_TOKEN` by default; workflows declare their own minimal `permissions:`; no `pull_request_target`.
- No GitHub Actions secret and no environment (A0011 invariant 2).
- CodeRabbit installed on this repository, configured by `.coderabbit.yaml`.
- Issues on; each Story has an issue with its Story id in the title (A0011 invariant 6).
