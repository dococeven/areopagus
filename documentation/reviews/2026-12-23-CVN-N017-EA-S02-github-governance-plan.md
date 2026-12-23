# Plan — `CVN-N017-EA-S02` — GitHub settings, CodeRabbit and governance wiring

**Story**: `CVN-N017-EA-S02` (Epic A — Foundation, Story A2) · **wp**: `wp#288` · **Issue**: #4 · **Date**: 2026-12-23 · **Revision**: 1

> Self-contained and public: nothing that may not be sent to an external model provider (A0012 invariant 4). No host, cluster, registry, key, real prompt, personal data or content of another repository. Examples use `example.invalid`. Every departure is marked **[DEPARTURE Dn]** and listed in §10.
>
> **History.** Revision 1: first draft.

## 1. Goal and scope

**Context** (for a reader without the repository): Areopagus is a hosted, API-first review service that runs an expert committee on dossiers. Story A1 (`CVN-N017-EA-S01`, merged as `40194c9`) gave the repository its governance layer: the guardrails G1–G6 defined in `.github/guardrails/policy.toml` and evaluated by `scripts/guardrails.py`, the `repo-hygiene` and `qa` CI jobs, the ADRs A0001–A0017, the process documents and the Claude Code settings. The checks run on every PR but nothing requires them yet, and the PR workflow evaluates the policy of the PR itself.

**This Story** makes the guardrails binding and wires the local governance: the owner applies the GitHub settings; the guardrail workflow judges each PR with the policy of the base branch (applicable) as well as its own (candidate); CodeRabbit is installed; `make obs-check` and the governance targets work from a private `.governance.mk`.

**In scope.**
- The GitHub settings of `documentation/process/GITHUB_SETUP.md`, applied by the owner (§3.3.1).
- The guardrail workflow evaluating the applicable and the candidate policy, and the committed differential test (§3.3.2).
- The verification of residual R10 against GitHub's current documentation (§2, fact 1).
- CodeRabbit installation on this repository (§3.3.3).
- The private `.governance.mk` and `make obs-check` for service `areopagus` (§3.3.4).
- Three corrections found while closing A1 (§3.3.5) **[DEPARTURE D1]**:
  - the Story states of `STORY_WORKFLOW.md`, aligned on the tracker's workflow;
  - the `.claude/settings.json` deny rule `Read(./.env.*)`, which also denies the fake-value `.env.example`;
  - the `git push` deny patterns, which match any command that contains `main` after a push.

**Exit.** Required checks `guardrails`, `repo-hygiene` and `qa` in force on `main`; the guardrail job fails when either policy fails; the differential test passes in CI; `make obs-check` passes (framing §13).

**Out of scope.**
- The design document, API contract and bundle schema (A3, `CVN-N017-EA-S03`).
- `pyproject.toml`, code and the removal of the `qa` skip (B1).
- Automatic verification of committee sessions against Areopagus (Epic D).

**Carried obligations** (from `documentation/process/CLAUDE_CODE_SESSIONS.md`, A2):
- [ ] Identity model and event types applied: required checks, no required approval; `pull_request` types list in force.
- [ ] Guardrails judge themselves: applicable and candidate policy; the differential test.
- [ ] Break-glass procedure in force after A2; liveness proofs kept as committed tests.
- [ ] Differential test recorded: a candidate policy dropping a G5 obligation, a PR without evidence; the candidate accepts, the applicable refuses, the result blocks.
- [ ] Also: whether a ruleset can require the guardrail workflow from the default branch is verified and recorded (R10); `make obs-check` passes.

## 2. Verified facts

**Confirmed (checked on 2026-12-23; the pages show no revision date):**

1. **Required workflows are an organization or enterprise rule.** "Ruleset workflows can be configured at the organization or enterprise level to require workflows to pass before merging pull requests"; "When you add this rule to a ruleset, in your organization settings, you specify the source repository and the workflow you want to enforce" (<https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets>). The repository-level list of rules (<https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets>) has no such rule. This repository belongs to a personal account, so **R10 cannot be removed by a ruleset**: the workflow file that judges a PR still comes from that PR. It stays a residual risk, mitigated by G5 (workflows are `sensitive`) and the owner's merge.
2. **A required status check can be pinned to its source app.** In "Require status checks to pass before merging", one "can select an app as the expected source of status updates"; "If the status is set by any other person or integration, merging won't be allowed" (available-rules page above). The three checks are pinned to GitHub Actions.
3. **Bypass for pull requests only.** Repository admins can be on the bypass list, and "For pull requests only" grants bypass "without allowing them to push directly to a repository"; the actor's changes leave "a clear trail of their changes in the pull request and audit log" (<https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository>). This is the break-glass path.
4. **Reviewer-team rules do not apply.** "Not available on user-owned repositories as they do not contain teams" (available-rules page). Consistent with the identity model: no required approval, no `CODEOWNERS`.
5. **Secret scanning and push protection.** "Public repositories: Secret scanning runs automatically for free." Repository-level push protection "is disabled by default, and can be enabled by a repository administrator" (<https://docs.github.com/en/code-security/secret-scanning/introduction/about-secret-scanning>, <https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection>). A2 enables it if the settings page offers it for this repository; otherwise the user-level push protection, "enabled by default" for pushes to public repositories, remains, and the gap is recorded.
6. **Dependabot.** Security updates have their own toggle ("click Enable to enable the feature or Disable to disable it"); version updates exist only through a `dependabot.yml`, which this repository does not have (<https://docs.github.com/en/code-security/dependabot/dependabot-security-updates/configuring-dependabot-security-updates>). So alerts on, security updates off, no version updates (A0006).
7. **Squash only.** Merge methods are separate settings ("Allow squash merging"; "If you select more than one merge method, collaborators can choose…") (<https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/configuring-commit-squashing-for-pull-requests>).
8. **State of the repository after A1.** `main` holds the policy (`40194c9`); on PR #6, `repo-hygiene` and `qa` passed, `guardrails` reported G1, G2, G4, G6 green and G3, G5 red (no evidence block), as planned. The tracker's Story workflow uses: New, In specification, Specified, In progress, Developed, In testing, Tested, Closed, with On hold, Test failed and Rejected (the transitions of wp#287 followed it).

**Assumed (not re-verified):**
- The owner's GitHub account is the only collaborator, with the admin role.
- **Repository rulesets are available on this public repository of a free personal account.** No page read on 2026-12-23 states it: "About rulesets" names only GitHub Team and Enterprise, and the other pages read give no plan statement. A2 confirms it by creating the ruleset (§7 step 3); if the settings page refuses, A2 stops and returns to the owner with classic branch protection as the alternative.

**Could not verify** (each with an owner Story and a stop rule):
- Whether the owner's private governance tooling provides an observability check for service `areopagus` before the service exists (C1 deploys it). **Stop rule:** if it cannot pass before C1, A2 stops and returns to the owner (Q2) rather than making `obs-check` pass trivially.
- CodeRabbit's plan and permissions for a public repository owned by a personal account. **Stop rule:** the owner installs it with access to this repository only; if it asks for more, A2 records it and the owner decides.

## 3. Approach

### 3.1 Order of work on the branch `chore/cvn-n017-ea-s02-github-governance`

1. Dossier (this file), committee `plan_review`, verdict.
2. Repository changes of §3.2, with tests; local checks.
3. PR. It changes `sensitive` paths, so it needs a committee `pr_review` and the evidence block (G5). It is the first PR judged by an applicable policy (A1's, from `main`).
4. The owner applies the settings of §3.3.1 **after** this PR is merged (Q1), then records them in the PR thread with the ruleset id.
5. Proofs of §7 steps 3–5 on a scratch PR; then the Story is closed.

### 3.2 File list

| File | Content |
|---|---|
| `.github/workflows/pr-workflow-guardrails.yml` | Two evaluations in one job `guardrails`: the applicable policy, from the base commit's `.github/guardrails/` and `scripts/` extracted with `git archive` into `$RUNNER_TEMP/applicable`; then the candidate, from the PR. Each step `if: ${{ !cancelled() }}`; the job fails if either fails. The step summary shows both result tables |
| `scripts/guardrails.py` | `--label applicable|candidate` (printed in each result line and summary); no change to the rules |
| `scripts/tests/test_differential.py` | The differential test of §3.3.2 |
| `documentation/process/GITHUB_SETUP.md` | The exact ruleset (§3.3.1), the R10 result with links and date, the break-glass steps, the record of what the owner applied |
| `documentation/process/STORY_WORKFLOW.md` | States aligned on the tracker's workflow (§3.3.5) |
| `CLAUDE.md`, `.claude/skills/story-advance/SKILL.md`, `.claude/skills/create-story/SKILL.md` | State names updated to match |
| `.claude/settings.json` | Deny rules corrected (§3.3.5) |
| `documentation/process/GOVERNANCE_TOOLING.md` | The `.governance.mk` variables as wired, and what `obs-check` verifies (Q2) |
| `documentation/process/COMMITTEE_CONTEXT.md` | Version 7: R10 result, ruleset in force, states |
| `SECURITY.md` | R10 restated as accepted with its mitigation; push-protection result |

`.governance.mk` is created by the owner, git-ignored, never committed.

### 3.3 Design details

#### 3.3.1 GitHub settings (applied by the owner)

The agent never calls `gh api` on rulesets or branch protection, never merges and never pushes to `main` (A0010 invariant 5; `.claude/settings.json`).

| Setting | Value |
|---|---|
| Ruleset `main` | Target: default branch. Enforcement: Active |
| Rules | Restrict deletions; block force pushes; require a pull request before merging with **0** required approvals (the author cannot approve their own PR, fact 4); require status checks `guardrails`, `repo-hygiene`, `qa`, each with source **GitHub Actions** (fact 2); require linear history |
| Bypass list | Repository admin, mode **For pull requests only** (fact 3): break-glass only, no direct push to `main`, even for the owner |
| Merge methods | Squash only; merge commits and rebase merging off (fact 7); delete head branches on merge |
| Security | Dependabot alerts on; Dependabot security updates off; no `dependabot.yml` (fact 6); secret scanning on; push protection on if offered (fact 5) |
| Actions | Workflow permissions read-only by default; Actions may not create or approve pull requests |
| CodeRabbit | Installed with access to this repository only (§3.3.3) |

Because the agent acts under the owner's identity, the admin bypass is also within the agent's reach through `gh pr merge --admin`; the deny rule on `gh pr merge` is the control (R9 limits apply), and the ruleset's audit trail records any bypass.

#### 3.3.2 Applicable and candidate policy

- **Applicable**: `git archive "$BASE_SHA" .github/guardrails scripts | tar -x -C "$RUNNER_TEMP/applicable"`, then `python3 "$RUNNER_TEMP/applicable/scripts/guardrails.py" --policy "$RUNNER_TEMP/applicable/.github/guardrails/policy.toml" --repo . --label applicable`. Base code is trusted (it passed its own review); it reads the PR only as data (title, body, labels, git objects).
- **Candidate**: the PR's `scripts/guardrails.py` with the PR's policy, `--label candidate`. Its tests run in `repo-hygiene` (`script_tests`).
- **Result**: the job fails if either evaluation fails. A change to the policy must satisfy the applicable policy (it is `sensitive`, so it needs a review) and pass the candidate's tests.
- **Base without policy** (only A1, now merged): the applicable step fails with `event=guardrails_refused reason=no_applicable_policy`; no exception remains after A2.
- **Differential test** (`test_differential.py`, committed): a temporary git history whose base holds the real policy and whose head weakens the candidate by removing `scripts/` from the `sensitive` prefixes, with a PR changing `scripts/guardrails.py` and no evidence block. Expected: the candidate passes G5, the applicable fails G5, the combined result fails. A second case where both pass (a documentation-only PR) proves the test is not vacuous.
- **R10 stays** (fact 1): the workflow file comes from the PR, so a PR can still remove the applicable step. Mitigation: `.github/` is `sensitive` (G5 review), the owner merges, and the required check `guardrails` is pinned to GitHub Actions.

#### 3.3.3 CodeRabbit

The owner installs the CodeRabbit GitHub App with access to this repository only. `.coderabbit.yaml` (A1) already holds the generated path instructions; A2 adds nothing to it. CodeRabbit is advisory, never a required check.

#### 3.3.4 `.governance.mk` and `make obs-check`

- The owner creates `.governance.mk` (git-ignored) with `GOV_DIR` and the commands `GOV_OBS_CHECK`, `GOV_COMMITTEE`, `GOV_STORY_CREATE`, `GOV_STORY_STATE`, `GOV_MEETING` (`GOVERNANCE_TOOLING.md`). No committed file names the tooling or its location.
- `make obs-check` runs `scripts/gov.sh obs-check`. What it verifies before the service exists is Q2.
- From then on, the skills `/committee-review`, `/create-story`, `/story-advance` and `/cr-round` run instead of the manual steps used for A1.

#### 3.3.5 Corrections found while closing A1 **[DEPARTURE D1]**

- **Story states.** `STORY_WORKFLOW.md` names eight states (New, Planned, Plan in review, Ready, In progress, In review, Done, Closed) that do not exist in the tracker. They are replaced by the tracker's workflow (fact 8), with the gate that each transition requires:

  | State | Entered when |
  |---|---|
  | New | Story created |
  | In specification | Plan dossier being written |
  | Specified | Plan verdict `PASSED`, or a waiver |
  | In progress | Branch created; implementation started |
  | Developed | Implementation complete, local checks green, PR open |
  | In testing | PR under review (committee `pr_review`, CodeRabbit, owner) |
  | Tested | Review accepted, required checks green |
  | Closed | Merged by the owner |
  | On hold, Test failed, Rejected | As the tracker defines them |

- **`.env` read rule.** `Read(./.env.*)` is removed; `Read(./.env)` stays. `.env.example` holds fake values only and must stay readable.
- **`git push` rules.** `Bash(git push * main*)` matched any command that names `main` after a push (for example `gh pr create --base main` in the same command). Replaced by `Bash(git push *origin main)`, `Bash(git push *origin main *)`, `Bash(git push *:main)`, `Bash(git push *:main *)`, `Bash(git push *HEAD:main*)`. A bare `git push` on a local `main` is not caught by any pattern; the ruleset (no direct push, bypass for pull requests only) is the control, the deny rules are defence in depth.

## 4. ADR check

- **New or changed ADRs**: none. A2 applies decisions already taken.
- **ADRs that apply**: A0006 (no update PRs; Actions pinned), A0009 (secret scanning, push protection), A0010 (checks required, owner merges, agent never pushes to `main`; break-glass as the only exception), A0011 (identifiers only; tracker credential stays in the tooling), A0012 (evidence block; the owner checks the session exists), A0013 (`obs-check` first in every skill).

## 5. Dependencies

None.

## 6. Risks and rollback

| # | Risk | Mitigation |
|---|---|---|
| R1 | Required checks block their own fix (a broken guardrail) | Break-glass: admin bypass for pull requests only, then a `chore(break-glass)` PR within one working day recording the reason and the bypassed checks |
| R2 | This PR is the first judged by the applicable policy and changes `sensitive` paths | A committee `pr_review` before merge (§3.1 step 3); the settings are applied only after the merge (Q1) |
| R3 | `make obs-check` cannot pass before the service exists | Q2; stop rule of §2 |
| R10 | The workflow that judges a PR comes from that PR (fact 1) | Accepted: G5 review of `.github/`, owner merge, check pinned to GitHub Actions |
| R12 | The agent, acting under the owner's identity, could use the admin bypass | `gh pr merge` denied; bypass recorded in the audit trail |

**Rollback.** Before merge: close the PR. After merge: revert PR. Settings: the owner disables or deletes the ruleset; nothing else depends on it.

## 7. Test plan

1. **Committed**:
   - `test_differential.py` (§3.3.2);
   - `test_rules.py` keeps one negative and one positive case per rule, and the liveness cases (removing a label or the evidence block fails again);
   - the existing 73 tests stay green.
2. **This PR**: the job shows both evaluations; G5 fails until the evidence block exists, then passes in both.
3. **After the settings** (scratch PR, not merged, each result linked in A2's PR thread):
   - a PR with a red `guardrails` cannot be merged;
   - a PR touching `scripts/` without evidence is refused by the applicable evaluation;
   - a direct push to `main` is refused for the owner too;
   - a status posted by another integration does not satisfy a required check (if testable without a token, else recorded as not tested).
4. **Locally**: `make obs-check` passes; the four skills start; the corrected deny rules deny `git push origin main` and allow `git push -u origin <branch>` in a command that also names `main` later; `.env.example` is readable.

No test calls the real model API or needs a real key.

## 8. Success criteria

- Ruleset active with the three required checks pinned to GitHub Actions; squash only; bypass for pull requests only.
- The guardrail job evaluates both policies; the differential test passes in CI.
- R10 result recorded with links and date in `GITHUB_SETUP.md` and `SECURITY.md`.
- `make obs-check` passes; the skills replace the manual steps.
- `STORY_WORKFLOW.md` matches the tracker's states.

**Sensitive paths**: yes (`.github/`, `scripts/`, `.claude/settings.json`, `CLAUDE.md`, `COMMITTEE_CONTEXT.md`) — the PR needs a committee `pr_review` and the `committee_review` evidence block (G5).

## 9. Questions for the owner

| # | Question | Recommendation |
|---|---|---|
| Q1 | Apply the ruleset before or after this PR merges? | **Decided 2026-12-23 by the owner: after.** this PR then merges under the same conditions as A1 plus the applicable policy, and the ruleset's first PR is a clean one |
| Q2 | What does `make obs-check` verify before the service exists (C1)? | The tooling's probe that the observability backend accepts and returns a test event for service `areopagus`; if it cannot, `obs-check` reports `not_deployed` and A2's exit criterion becomes "the probe runs and the backend answers" |
| Q3 | Push protection at repository level if the settings page requires a paid feature for it? | Keep the user-level push protection and record the gap in `SECURITY.md`; no paid plan for A2 |

## 10. Departures

| # | Departure | Where |
|---|---|---|
| D1 | Three corrections found while closing A1 are added to A2's scope: Story states, `.env` read rule, `git push` deny patterns | §1, §3.3.5 |

## 11. Question for the committee

1. Is the applicable-and-candidate design of §3.3.2 sufficient given that R10 cannot be removed on a personal-account repository (fact 1)?
2. Are the ruleset values of §3.3.1 complete and minimal for the identity model (owner identity, no required approval, bypass for pull requests only)?
3. Is the differential test of §3.3.2 a sufficient proof of "guardrails judge themselves"?
4. Is the Story-state mapping of §3.3.5 consistent with A0010 and the gates of the process?

---

## Verdict

**Verdict**: `PASSED | REJECTED | INCONCLUSIVE` · **Date**: YYYY-MM-DD · **Committee session**: `<8 hex>` · **Meeting**: `meeting#<n>`

**Blockers**:

**Owner decision**:

**Waiver**:
