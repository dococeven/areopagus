# Plan — `CVN-N017-EA-S02` — GitHub settings, CodeRabbit and governance wiring

**Story**: `CVN-N017-EA-S02` (Epic A — Foundation, Story A2) · **wp**: `wp#288` · **Issue**: #4 · **Date**: 2026-12-23 · **Revision**: 2 (approved with conditions, §13)

> Self-contained and public: nothing that may not be sent to an external model provider (A0012 invariant 4). No host, cluster, registry, key, real prompt, personal data or content of another repository. Examples use `example.invalid`. Every departure is marked **[DEPARTURE Dn]** and listed in §10. Every finding of the review of revision 1 is traced in §12.
>
> **History.** Revision 1: first draft; owner review REJECTED (blockers B1, B2, Q2; improvements M1–M7, P2). Revision 2: the applicable evaluator is called only through A1's interface by a gate script (B1); the self-judging proof is split into a policy-injection test, git integration tests and a gate matrix (B2); `make obs-check` becomes an end-to-end governance probe (Q2); strict status checks, an owner checklist for control files, an empty bypass list, the example environment file renamed, state conditions, target configuration separated from evidence, a complete rollback, the test matrix T01–T16 and the traceability table. The architecture, the personal GitHub account, the single-owner identity model and the decision to apply the settings after this PR merges (Q1) are unchanged. Owner review of revision 2: `PASSED`, no further planning revision; its conditions are §13 and are carried out during implementation.

## 1. Goal and scope

**Context** (for a reader without the repository): Areopagus is a hosted, API-first review service that runs an expert committee on dossiers. Story A1 (`CVN-N017-EA-S01`, merged as `40194c9`) gave the repository its governance layer: the guardrails G1–G6 defined in `.github/guardrails/policy.toml` and evaluated by `scripts/guardrails.py`, the `repo-hygiene` and `qa` CI jobs, the ADRs A0001–A0017, the process documents and the Claude Code settings. The checks run on every PR but nothing requires them yet, and the PR workflow evaluates the policy of the PR itself.

**This Story** makes the guardrails binding and wires the local governance: the owner applies the GitHub settings; the guardrail job judges each PR with the policy and evaluator of the base branch (applicable) as well as its own (candidate), and passes only if both pass; CodeRabbit is installed; `make obs-check` becomes an end-to-end probe of the governance observability path, and the governance targets work from a private `.governance.mk`.

**In scope.**
- The target GitHub configuration in `documentation/process/GITHUB_SETUP.md`, applied by the owner after merge (§3.3.1), with its evidence recorded outside the PR (§3.3.7).
- The gate script and the guardrail workflow evaluating the applicable and the candidate policy (§3.3.2), with the tests of §7.
- The verification of residual R10 against GitHub's current documentation (§2, fact 1) and the owner checklist that mitigates it (§3.3.3).
- CodeRabbit installation on this repository (§3.3.4).
- The private `.governance.mk` and the `make obs-check` probe contract (§3.3.5).
- Corrections found while closing A1 (§3.3.6) **[DEPARTURE D1]**:
  - the Story states of `STORY_WORKFLOW.md`, aligned on the tracker's workflow, with entry conditions;
  - the example environment file renamed `env.example`, so that the deny rule `Read(./.env.*)` stays whole;
  - the `git push` deny patterns, which match any command that contains `main` after a push.

**Exit.** Required checks `guardrails`, `repo-hygiene` and `qa` in force on `main` in strict mode; the gate fails unless both evaluations pass; T01–T14 pass in CI; T15–T16 recorded; `make obs-check` passes with a probe read back (framing §13).

**Out of scope.**
- The design document, API contract and bundle schema (A3, `CVN-N017-EA-S03`).
- `pyproject.toml`, code and the removal of the `qa` skip (B1).
- Automatic verification of committee sessions against Areopagus (Epic D).
- The implementation of the probe inside the owner's private tooling: A2 defines the contract Areopagus requires and checks it (§3.3.5); the tooling meets it outside this repository.

**Carried obligations** (from `documentation/process/CLAUDE_CODE_SESSIONS.md`, A2):
- [ ] Identity model and event types applied: required checks, no required approval; `pull_request` types list in force.
- [ ] Guardrails judge themselves: applicable and candidate policy; the gate and its tests (T02–T09).
- [ ] Break-glass procedure in force after A2 (§3.3.1); liveness proofs kept as committed tests (T10).
- [ ] Differential case recorded: a candidate policy dropping a G5 obligation, a PR without evidence; the candidate accepts, the applicable refuses, the result blocks (T06, T08).
- [ ] Also: whether a ruleset can require the guardrail workflow from the default branch is verified and recorded (R10, fact 1); `make obs-check` passes (T16).

## 2. Verified facts

**Confirmed (checked on 2026-12-23; the pages show no revision date):**

1. **Required workflows are an organization or enterprise rule.** "Ruleset workflows can be configured at the organization or enterprise level to require workflows to pass before merging pull requests"; "When you add this rule to a ruleset, in your organization settings, you specify the source repository and the workflow you want to enforce" (<https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets>). The repository-level list of rules (<https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets>) has no such rule. This repository belongs to a personal account, so **R10 cannot be removed by a ruleset**: the workflow file that judges a PR still comes from that PR. It stays a residual risk, mitigated as in §3.3.3.
2. **A required status check can be pinned to its source app.** In "Require status checks to pass before merging", one "can select an app as the expected source of status updates"; "If the status is set by any other person or integration, merging won't be allowed" (available-rules page above). The three checks are pinned to GitHub Actions.
3. **Bypass for pull requests only.** Repository admins can be on the bypass list, and "For pull requests only" grants bypass "without allowing them to push directly to a repository"; the actor's changes leave "a clear trail of their changes in the pull request and audit log" (<https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository>). This is the mode of the temporary break-glass entry (§3.3.1).
4. **Reviewer-team rules do not apply.** "Not available on user-owned repositories as they do not contain teams" (available-rules page). Consistent with the identity model: no required approval, no `CODEOWNERS`.
5. **Secret scanning and push protection.** "Public repositories: Secret scanning runs automatically for free." Repository-level push protection "is disabled by default, and can be enabled by a repository administrator" (<https://docs.github.com/en/code-security/secret-scanning/introduction/about-secret-scanning>, <https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection>). A2 enables it if the settings page offers it for this repository; otherwise the user-level push protection, "enabled by default" for pushes to public repositories, remains, and the gap is recorded (Q3).
6. **Dependabot.** Security updates have their own toggle ("click Enable to enable the feature or Disable to disable it"); version updates exist only through a `dependabot.yml`, which this repository does not have (<https://docs.github.com/en/code-security/dependabot/dependabot-security-updates/configuring-dependabot-security-updates>). So alerts on, security updates off, no version updates (A0006).
7. **Squash only.** Merge methods are separate settings ("Allow squash merging"; "If you select more than one merge method, collaborators can choose…") (<https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/configuring-commit-squashing-for-pull-requests>).
8. **State of the repository after A1.** `main` holds the policy and evaluator at `40194c9`. That evaluator accepts only `--policy`, `--repo` and `--digest`, reads `PR_TITLE`, `PR_BODY`, `PR_LABELS`, `BASE_SHA`, `HEAD_SHA` from the environment, and exits 0 (pass), 1 (a rule fails) or 2 (missing input); it has no `--label` option. On PR #6, `repo-hygiene` and `qa` passed, `guardrails` reported G1, G2, G4, G6 green and G3, G5 red (no evidence block), as planned. The CI checkout of `repo-hygiene` is shallow. The tracker's Story workflow uses: New, In specification, Specified, In progress, Developed, In testing, Tested, Closed, with On hold, Test failed and Rejected (the transitions of wp#287 followed it).
9. **Rulesets on GitHub Free.** "Rulesets are available in public repositories with GitHub Free and GitHub Free for organizations" (<https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets>, quoted by the owner's review on 2026-12-23; the page's availability note was not rendered in the agent's own fetches). The operational proof on this repository stays an acceptance criterion: the ruleset is created (§3.1 step 5); if the settings page refuses, A2 stops and returns to the owner with classic branch protection as the alternative.
10. **A0010 and A0013 wording.** A0010 says "Stories through the eight states of `STORY_WORKFLOW.md`" and names no state except `In progress` (invariant 4, "One Story `In progress` at a time"). A0013 names the service `areopagus` and requires `make obs-check` first in every governance skill (invariant 4); it says nothing about the probe's service name.

**Assumed (not re-verified):**
- The owner's GitHub account is the only collaborator, with the admin role.
**Could not verify** (each with an owner Story and a stop rule):
- Whether the owner's private governance tooling can meet the probe contract of §3.3.5 (emit, read back through the collector and Loki, bounded timeout). **Stop rule:** if it cannot, A2 stops before `In testing` and returns to the owner; `make obs-check` is never made to pass by a weaker check.
- CodeRabbit's plan and permissions for a public repository owned by a personal account. **Stop rule:** the owner installs it with access to this repository only; if it asks for more, A2 records it and the owner decides.

## 3. Approach

### 3.1 Order of work on the branch `chore/cvn-n017-ea-s02-github-governance`

1. Dossier (this file), committee `plan_review`, verdict.
2. Repository changes of §3.2, with T01–T14; local checks.
3. PR. It changes `sensitive` paths, so it needs a committee `pr_review` and the evidence block (G5). It is the first PR judged by an applicable policy (A1's evaluator and policy, from `main`).
4. The owner merges (owner checklist of §3.3.3).
5. The owner applies the target configuration of §3.3.1 **after** the merge (Q1) and records the evidence (§3.3.7).
6. T15 on a scratch PR and T16 locally; results recorded (§3.3.7); then the Story is closed (§3.3.6).

### 3.2 File list

| File | Content |
|---|---|
| `scripts/guardrails_gate.py` | New, standard library only. Extracts the base's `.github/guardrails/` and `scripts/` with `git archive`, runs the applicable and the candidate evaluator as subprocesses with A1's interface, combines the results (§3.3.2) |
| `.github/workflows/pr-workflow-guardrails.yml` | One job `guardrails` that runs the gate; the step summary shows both result tables |
| `.github/workflows/ci.yml` | `repo-hygiene` checkout with `fetch-depth: 0`, so that T01 finds `40194c9` |
| `scripts/guardrails.py` | **Unchanged** (compatibility invariant, §3.3.2) |
| `scripts/gov.sh` | `obs-check` accepts success only with a matching probe line (§3.3.5) |
| `scripts/tests/test_gate.py`, `test_selfjudge.py`, `test_obs_check.py`, `test_settings.py` | T01–T09, T11–T13 (§7) |
| `scripts/tests/test_hygiene.py` | T14: `env.example` allowed, `.env.example` and other `.env.*` refused |
| `.github/guardrails/policy.toml` | `private_file_patterns`: the `.env.example` exception removed (every `.env.*` is private) |
| `env.example` | Renamed from `.env.example`, same fake values (§3.3.6) |
| `.gitignore` | `!.env.example` removed |
| `.claude/settings.json` | `Read(./.env)` and `Read(./.env.*)` kept; `git push` patterns corrected (§3.3.6) |
| `.github/PULL_REQUEST_TEMPLATE.md` | The owner checklist for control files (§3.3.3) |
| `documentation/process/GITHUB_SETUP.md` | The target configuration (§3.3.1), R10 with links and date, break-glass, rollback; no evidence |
| `documentation/process/STORY_WORKFLOW.md` | States and entry conditions (§3.3.6) |
| `documentation/process/GOVERNANCE_TOOLING.md` | The `.governance.mk` variables and the probe contract (§3.3.5) |
| `CLAUDE.md`, `.claude/skills/story-advance/SKILL.md`, `.claude/skills/create-story/SKILL.md` | State names updated |
| `documentation/adr/A0009-public-repository-hygiene.md` | Invariant 1: `env.example` instead of `.env.example`; wording only (§4) |
| `documentation/adr/index.md`, `documentation/process/COMMITTEE_CONTEXT.md` | Updated as G4 requires; COMMITTEE_CONTEXT version 7: R10 result, gate, ruleset target, states |
| `SECURITY.md` | R10 accepted with its mitigation; push-protection target (the result goes in the evidence, §3.3.7) |

`.governance.mk` is created by the owner, git-ignored, never committed.

### 3.3 Design details

#### 3.3.1 Target GitHub configuration (applied by the owner)

The agent never calls `gh api` on rulesets or branch protection, never merges and never pushes to `main` (A0010 invariant 5; `.claude/settings.json`).

| Setting | Value |
|---|---|
| Ruleset `main` | Target: default branch. Enforcement: Active |
| Rules | Restrict deletions; block force pushes; require a pull request before merging with **0** required approvals (the author cannot approve their own PR, fact 4); require status checks `guardrails`, `repo-hygiene`, `qa`, each with source **GitHub Actions** (fact 2), and **require branches to be up to date before merging: on**; require linear history |
| Bypass list | **Empty.** No one, the owner included, bypasses the ruleset in normal operation |
| Merge methods | Squash only; merge commits and rebase merging off (fact 7); delete head branches on merge |
| Security | Dependabot alerts on; Dependabot security updates off; no `dependabot.yml` (fact 6); secret scanning on; push protection on if offered (fact 5, Q3) |
| Actions | Workflow permissions read-only by default; Actions may not create or approve pull requests |
| CodeRabbit | Installed with access to this repository only (§3.3.4) |

**Strict mode and evidence.** With "up to date" on, a PR behind `main` must be updated before merge. An update changes the head, so the `committee_review` evidence (bound to `reviewed_head_sha`) no longer matches and the `pr_review` must be re-run. Accepted: one Story is in progress at a time, so `main` rarely moves under an open PR; the author updates the branch from `main` **before** requesting the `pr_review`.

**Break-glass** (a broken required check blocks its own fix):
1. The owner adds the repository admin role to the bypass list, mode **For pull requests only** (fact 3).
2. The owner merges the fix PR, with the bypass recorded in the PR and the audit log.
3. The owner removes the bypass entry immediately after the merge; the bypass list is empty again.
4. Within one working day, a `chore(break-glass)` PR records the date, the reason, the bypassed checks and the ruleset history showing the entry added and removed.

With the bypass list empty, `gh pr merge --admin` gives the agent nothing to bypass; the bypass window is the one period where the deny rule on `gh pr merge` is the only control (R12).

#### 3.3.2 Applicable and candidate policy: the gate

- **Gate** (`scripts/guardrails_gate.py`, run by the job `guardrails`):
  1. Extract `git archive "$BASE_SHA" .github/guardrails scripts` into `$RUNNER_TEMP/applicable`.
  2. **Applicable**: `python3 $RUNNER_TEMP/applicable/scripts/guardrails.py --policy $RUNNER_TEMP/applicable/.github/guardrails/policy.toml --repo .`, with the PR's `PR_TITLE`, `PR_BODY`, `PR_LABELS`, `BASE_SHA`, `HEAD_SHA` in the environment. Base code is trusted (it passed its own review); it reads the PR only as data.
  3. **Candidate**: the PR's `scripts/guardrails.py` with the PR's policy, the same arguments and environment. Its own tests run in `repo-hygiene` (`script_tests`).
  4. Each evaluation runs with a timeout. The gate prints `evaluation=applicable|candidate base=<sha> outcome=PASS|FAIL|ERROR exit=<n>`, then both evaluators' result lines under a heading, and writes both tables to the step summary.
  5. **Result**: `PASS` if and only if both outcomes are `PASS`. Exit 0 is `PASS`; exit 1 is `FAIL`; anything else (exit 2, another code, a crash, a timeout, a missing evaluator or policy, a failed extraction) is `ERROR`; `FAIL` or `ERROR` on either side fails the gate. A failed extraction prints `event=guardrails_refused reason=no_applicable_policy`.
- **Compatibility invariant.** The gate calls the applicable evaluator only with the interface frozen at `40194c9` (fact 8): `--policy`, `--repo` and the five environment variables. Labels ("applicable", "candidate") come from the gate, never from an evaluator option. A change to this interface takes two PRs: the first adds the new interface while keeping the old one, the second uses it once the first is on `main`. T01 checks the invariant against the real A1 commit.
- **What the gate proves.** A change that weakens the policy must still satisfy the applicable policy, which is the one already on `main`. Because `.github/` and `scripts/` are `sensitive` in that policy, any change to the policy, the evaluator or the gate needs the evidence block (G5), whatever the candidate says. T06–T09 prove it.
- **R10 stays** (fact 1): the workflow file comes from the PR, so a PR can still remove the gate step. Mitigation in §3.3.3.

#### 3.3.3 Mitigation of R10: owner checklist for control files

A PR that changes any of `.github/workflows/`, `.github/actions/`, `.github/guardrails/`, `scripts/guardrails.py`, `scripts/guardrails_gate.py`, `scripts/hygiene.py`, `scripts/check_pins.py` or `scripts/gov.sh` is merged only after the owner has checked, in this PR, that:

- [ ] the log of the job `guardrails` shows both lines `evaluation=applicable` (with `base=` the PR's base SHA) and `evaluation=candidate`, both `outcome=PASS`;
- [ ] the workflow diff neither removes nor weakens the gate step, its `if` conditions or its trigger types;
- [ ] the three required checks are still reported by GitHub Actions, under their names;
- [ ] the committee `pr_review` evidence block matches the current head.

The checklist is a section of `.github/PULL_REQUEST_TEMPLATE.md` and of `GITHUB_SETUP.md`. It does not remove R10: a PR that disables the gate is caught only if the owner applies the checklist. The residual risk is stated as such in `SECURITY.md`.

#### 3.3.4 CodeRabbit

The owner installs the CodeRabbit GitHub App with access to this repository only. `.coderabbit.yaml` (A1) already holds the generated path instructions; A2 adds nothing to it. CodeRabbit is advisory, never a required check.

#### 3.3.5 `.governance.mk` and the `make obs-check` probe

- The owner creates `.governance.mk` (git-ignored) with `GOV_DIR` and the commands `GOV_OBS_CHECK`, `GOV_COMMITTEE`, `GOV_STORY_CREATE`, `GOV_STORY_STATE`, `GOV_MEETING` (`GOVERNANCE_TOOLING.md`). No committed file names the tooling or its location.
- **Probe contract** (in `GOVERNANCE_TOOLING.md`), which the command `GOV_OBS_CHECK` must meet:
  1. Generate a unique `probe_id` (a random UUID).
  2. Emit one synthetic `governance_probe` event with that `probe_id`, `service.name` = `areopagus-governance`, through the collector.
  3. Query Loki for that `probe_id` until it is found or a bounded timeout (60 s) expires.
  4. Exit 0 and print `event=governance_probe result=found probe_id=<id>` only when the event was read back; otherwise exit non-zero with `result=not_found`, `result=export_failed` or `result=timeout`. An event accepted by the collector but not found in Loki is a failure. There is no default success and no "the backend answers" fallback.
- **Areopagus-side check** (`scripts/gov.sh`): for `obs-check`, the command's exit 0 is accepted only if its output contains a line `event=governance_probe result=found probe_id=` followed by a UUID; otherwise `gov.sh` exits 2 with `event=gov_refused capability=obs-check reason=probe_not_confirmed`. T11 tests it with stub commands.
- **Service name.** `areopagus` (A0013) stays the running service's name. The probe uses `areopagus-governance` so that a governance probe is never counted as the service's `heartbeat`; A0013 needs no change (fact 10).
- From then on, the skills `/committee-review`, `/create-story`, `/story-advance` and `/cr-round` run instead of the manual steps used for A1.

#### 3.3.6 Corrections found while closing A1 **[DEPARTURE D1]**

- **Story states.** `STORY_WORKFLOW.md` names eight states (New, Planned, Plan in review, Ready, In progress, In review, Done, Closed) that do not exist in the tracker. They are replaced by the tracker's workflow (fact 8): eight main states, which keeps A0010's "eight states" true, plus three exception states.

  | State | Entered when |
  |---|---|
  | New | Story created in the tracker, with its GitHub issue |
  | In specification | Plan dossier being written or revised; also after a committee `REJECTED` or `INCONCLUSIVE` on the plan |
  | Specified | Plan verdict `PASSED`, or `REJECTED`/`INCONCLUSIVE` with a complete owner waiver |
  | In progress | Branch created, implementation started; no other Story in In progress, Developed, In testing or Tested |
  | Developed | Implementation complete, local checks green, PR open |
  | In testing | PR under review: committee `pr_review` when sensitive, CodeRabbit rounds, owner checklist |
  | Tested | Review accepted, evidence matches the head, required checks green; ready for the owner's merge |
  | Closed | Merged by the owner, **and** every post-merge action done, every acceptance criterion of the plan met, and the evidence recorded (committee sessions logged as meetings, obligations carried) |
  | On hold | Work suspended by an owner decision, reason recorded; it returns to the state it left |
  | Test failed | A required check, a post-merge proof or an acceptance criterion fails after Developed; it returns to In progress |
  | Rejected | The owner abandons the Story, reason recorded. A committee `REJECTED` never rejects a Story: it sends the plan back to In specification |

  A0010 invariant 4 ("One Story `In progress` at a time") is read in `STORY_WORKFLOW.md` as covering In progress through Tested; the ADR text is unchanged.
- **`.env` read rule.** `Read(./.env)` and `Read(./.env.*)` both stay. The example file is renamed `.env.example` → `env.example`, which no deny rule matches, so the fake values stay readable and every `.env.*` file stays denied. The `private_file_patterns` exception for `.env.example` is removed, the `.gitignore` negation goes, A0009 invariant 1 names the new file.
- **`git push` rules.** `Bash(git push * main*)` matched any command that names `main` after a push (for example `gh pr create --base main` in the same command). Replaced by `Bash(git push *origin main)`, `Bash(git push *origin main *)`, `Bash(git push *:main)`, `Bash(git push *:main *)`, `Bash(git push *HEAD:main*)`. A bare `git push` on a local `main` is not caught by any pattern; the ruleset (no direct push, empty bypass list) is the control, the deny rules are defence in depth.

#### 3.3.7 Target configuration and evidence

- **Target configuration** (committed in this PR): `GITHUB_SETUP.md` and `SECURITY.md` say what the settings must be. They never claim that a setting is applied.
- **Evidence** (not committed): after the merge, the owner records in a comment on issue #4, mirrored as a comment on `wp#288`:
  - the ruleset id, a JSON export of the ruleset, and the settings applied, each against the target row of §3.3.1;
  - any target not applied and why (for example Q3);
  - the links to the T15 proofs and the T16 output (probe id, no other content).
- If the applied configuration departs from the target, a complementary `docs(CVN-N017-EA-S02)` PR corrects the target documents; the departure is decided by the owner, never by the agent.

## 4. ADR check

- **New ADRs**: none.
- **Changed ADR**: A0009 invariant 1, wording only: the example environment file is `env.example`. The decision (only one example file, fake values) is unchanged. The change touches `documentation/adr/`, so G3 (this dossier) and G4 (index and `COMMITTEE_CONTEXT.md`) apply.
- **ADRs that apply**: A0006 (no update PRs; Actions pinned), A0009 (secret scanning, push protection), A0010 (checks required, owner merges, agent never pushes to `main`; break-glass as the only exception; eight states), A0011 (identifiers only; tracker credential stays in the tooling), A0012 (evidence block; the owner checks the session exists), A0013 (`obs-check` first in every skill; service name).

## 5. Dependencies

- **Packages**: none. The gate and the tests use the standard library only; no manifest changes.
- **Operational dependencies**:

  | Dependency | Used for | If unavailable |
  |---|---|---|
  | GitHub (rulesets, Actions, secret scanning) | §3.3.1, the required checks | Stop rule of §2 (rulesets); Q3 (push protection) |
  | CodeRabbit GitHub App | Advisory review rounds | Not a required check; recorded, A2 continues |
  | OpenProject (through the owner's tooling) | Story states, evidence mirror | States moved by the owner by hand; recorded |
  | Observability path (collector, Loki, through the owner's tooling) | `make obs-check` probe | Stop rule of §2: A2 stops before In testing |

## 6. Risks and rollback

| # | Risk | Mitigation |
|---|---|---|
| R1 | Required checks block their own fix (a broken guardrail) | Break-glass of §3.3.1: temporary bypass entry, removed after the merge, recorded within one working day |
| R2 | This PR is the first judged by the applicable policy and changes `sensitive` paths | A committee `pr_review` before merge (§3.1 step 3); the settings are applied only after the merge (Q1) |
| R3 | The tooling cannot meet the probe contract | Stop rule of §2; never a weaker check |
| R10 | The workflow that judges a PR comes from that PR (fact 1) | Accepted residual: G5 review of `.github/` and `scripts/`, owner checklist (§3.3.3), check pinned to GitHub Actions, owner merge |
| R12 | The agent, acting under the owner's identity, could use an admin bypass | Bypass list empty outside break-glass; `gh pr merge` denied; any bypass in the audit log |
| R13 | Strict mode invalidates the evidence when `main` moves | Update from `main` before the `pr_review`; one Story in progress at a time |

**Rollback.** Before merge: close the PR. After merge, in this order:
1. **GitHub settings** (owner): delete the ruleset; restore the merge methods, the Actions permissions and the Dependabot toggles recorded in the evidence; secret scanning and push protection stay on.
2. **CodeRabbit** (owner): remove this repository from the app's access, or uninstall it.
3. **Repository**: a revert PR of the A2 squash commit restores A1's workflow, `guardrails.py` use, `gov.sh`, the old deny patterns, `.env.example`, `.gitignore`, `policy.toml`, A0009's wording and the documents. Done after step 1, so that a broken gate cannot block its own revert.
4. **Governance wiring** (owner): delete `.governance.mk`; the targets refuse again with `event=gov_refused reason=no_governance_mk`.
5. **Tracker**: `wp#288` back to In progress, with the reason.

## 7. Test plan

T01–T14 are committed and run in `script_tests`; T15–T16 are recorded in the evidence (§3.3.7). The 73 tests of A1 are the baseline and stay green.

| Id | Kind | What | Expected |
|---|---|---|---|
| T01 | Integration, real commit | The gate runs the evaluator and policy extracted from `40194c9` with the workflow's arguments, on a passing and a failing synthetic PR | Exit 0 and 1 respectively, never 2; the test fails (does not skip) if `40194c9` is absent |
| T02 | Unit, gate | Stub evaluators: applicable PASS × candidate PASS | Gate PASS |
| T03 | Unit, gate | PASS × FAIL, FAIL × PASS, FAIL × FAIL | Gate FAIL |
| T04 | Unit, gate | ERROR on either side or both: exit 2, exit 3, crash, timeout, missing evaluator, missing policy | Gate FAIL, outcome `ERROR` printed |
| T05 | Integration, gate | Base without `.github/guardrails/policy.toml` | Gate FAIL, `reason=no_applicable_policy` |
| T06 | Unit, policy injection | Same changed paths `["scripts/guardrails.py"]`, no evidence: base policy, then the policy without `scripts/` in `sensitive` | G5 fail, then G5 pass; combined in the gate: FAIL |
| T07 | Git integration | Temporary history; the PR removes `scripts/` from `sensitive` and changes `scripts/guardrails.py`, no evidence | Applicable FAIL (G5), candidate FAIL (G5: `policy.toml` is under `.github/`), gate FAIL |
| T08 | Git integration | The PR removes both `.github/` and `scripts/` from `sensitive`, no evidence | Candidate PASS, applicable FAIL, gate FAIL |
| T09 | Git integration | Documentation-only PR with a valid title and body | Both PASS, gate PASS (the tests are not vacuous) |
| T10 | Existing | The 73 tests of A1, including one negative and one positive case per rule and the liveness cases (removing a label or the evidence block fails again) | Green |
| T11 | Unit, `gov.sh` | Stub `GOV_OBS_CHECK`: exit 0 with a probe line; exit 0 without it; exit 0 with a malformed id; exit non-zero | Pass; then `reason=probe_not_confirmed` twice; then a non-zero exit |
| T12 | Static, settings | `.claude/settings.json` contains `Read(./.env)` and `Read(./.env.*)`; with glob matching, they match `.env`, `.env.local`, `.env.production`, `.env.test.local` and do not match `env.example` | As stated |
| T13 | Static, settings | The push patterns match `git push origin main`, `git push -f origin main`, `git push origin HEAD:main`, `git push origin x:main`; they do not match `git push -u origin chore/x && gh pr create --base main` | As stated |
| T14 | Unit, hygiene | `private-files`: `env.example` allowed; `.env.example`, `.env.local` refused | As stated |
| T15 | Manual, after settings (scratch PR, not merged) | A red `guardrails` blocks the merge; a branch behind `main` must be updated; a direct push to `main` is refused for the owner; the bypass list is empty; a status from another integration does not satisfy a check (if testable without a token, else recorded as not tested) | Each result linked in the evidence |
| T16 | Manual, local | `make obs-check` end to end, with the probe id found in Loki; Claude Code denies a Read of `.env.local` and allows a Read of `env.example`; the four skills start | Output recorded (probe id only) |

No test calls the real model API or needs a model provider key; T16 may need the owner's authentication to the observability backend, held by the private tooling.

## 8. Success criteria

- Ruleset active as in §3.3.1: three required checks pinned to GitHub Actions, strict mode, squash only, empty bypass list; evidence recorded (§3.3.7).
- The gate fails unless both evaluations pass; T01–T14 pass in CI.
- R10 recorded with links and date in `GITHUB_SETUP.md` and `SECURITY.md`; the owner checklist in the PR template.
- `make obs-check` passes with a probe read back; the skills replace the manual steps.
- `STORY_WORKFLOW.md` matches the tracker's states and their entry conditions.

**Sensitive paths**: yes (`.github/`, `scripts/`, `.claude/settings.json`, `.gitignore`, `CLAUDE.md`, `COMMITTEE_CONTEXT.md`) — the PR needs a committee `pr_review` and the `committee_review` evidence block (G5).

## 9. Questions for the owner

| # | Question | Recommendation |
|---|---|---|
| Q1 | Apply the ruleset before or after this PR merges? | **Decided 2026-12-23 by the owner: after.** This PR then merges under the same conditions as A1 plus the applicable policy, and the ruleset's first PR is a clean one |
| Q2 | What does `make obs-check` verify before the service exists (C1)? | **Decided by the owner's review of revision 1:** the end-to-end probe of §3.3.5, with no fallback |
| Q3 | Push protection at repository level if the settings page requires a paid feature for it? | Keep the user-level push protection and record the gap in the evidence and `SECURITY.md`; no paid plan for A2 |

## 10. Departures

| # | Departure | Where |
|---|---|---|
| D1 | Corrections found while closing A1 are added to A2's scope: Story states, example environment file renamed (with A0009's wording), `git push` deny patterns | §1, §3.3.6, §4 |

## 11. Questions for the committee

1. Do the gate of §3.3.2 and the owner checklist of §3.3.3 make the residual R10 acceptable on a personal-account repository (fact 1)?
2. Are the target settings of §3.3.1 complete and minimal for the identity model (owner identity, no required approval, empty bypass list, temporary break-glass)?
3. Do T01–T09 prove "guardrails judge themselves", including the compatibility with A1's evaluator?
4. Are the states and entry conditions of §3.3.6 consistent with A0010 and the gates of the process?

## 12. Traceability of the review of revision 1

| Finding | Correction | Acceptance criterion | Where |
|---|---|---|---|
| B1 — A1's evaluator has no `--label` | `guardrails.py` unchanged; the gate calls it with A1's interface only; labels from the gate; compatibility invariant with a two-PR rule | T01 green against `40194c9` | §3.3.2, §3.2 |
| B2 — the differential test is impossible as written | Split into policy injection (T06), git integration (T07–T09) and the gate matrix with `ERROR` (T02–T05) | T02–T09 green | §3.3.2, §7 |
| Q2 — `obs-check` must be an end-to-end probe | Probe contract (unique `probe_id`, `areopagus-governance`, read back from Loki, 60 s timeout, no default success); `gov.sh` refuses without the probe line | T11 green; T16 recorded with a probe id | §3.3.5 |
| M1 — rulesets on Free to Confirmed | Revision 2 kept it in Assumed; moved to Confirmed (fact 9) after the owner's second review quoted the page; operational proof kept | The ruleset exists (evidence) | §2 |
| M2 — strict mode | "Up to date before merging" on; consequence on the evidence stated | T15 (branch behind `main` must be updated) | §3.3.1, R13 |
| M3 — R10 mitigation circular | Owner checklist for control files, in the PR template and `GITHUB_SETUP.md`; residual risk stated | Checklist present in the template; ticked on this PR | §3.3.3 |
| M4 — keep `Read(./.env.*)` | Rule kept; `env.example`; hygiene exception and `.gitignore` negation removed; A0009 wording | T12, T14 green; T16 (Claude Code deny/allow) | §3.3.6, §4 |
| M5 — temporary bypass | Bypass list empty; break-glass adds then removes the entry | T15 (bypass list empty); break-glass steps in `GITHUB_SETUP.md` | §3.3.1, R12 |
| M6 — Closed and exception states | Entry conditions for every state; a committee `REJECTED` does not reject a Story; A0010 checked | `STORY_WORKFLOW.md` table as in §3.3.6 | §3.3.6, fact 10 |
| M7 — target vs evidence; rollback | Target committed; evidence in issue #4 and `wp#288`; complementary PR if the target changes; five-step rollback | Evidence comment covers every row of §3.3.1 | §3.3.7, §6 |
| P2 — test matrix | T01–T16 | All committed tests green; manual ones recorded | §7 |
| Editorial — step numbers, truncated cell, dependencies, baseline | Steps renumbered (§3.1 step 6 refers to T15–T16); `--label` no longer exists; operational dependencies listed; 73 tests as baseline | Review of this revision | §3.1, §3.2, §5, §7 |

## 13. Conditions of the owner's review of revision 2

The review returned `PASSED` with no blocker and asked for these changes during implementation. They take precedence over the sections above where they differ; the implementation's documents and tests follow them.

| # | Condition | Implementation | Acceptance |
|---|---|---|---|
| C1 | Distinguish the three SHAs | `BASE_SHA` = `github.event.pull_request.base.sha`, `HEAD_SHA` = `github.event.pull_request.head.sha`. The applicable evaluator and policy are loaded from `BASE_SHA`, the candidate evaluator and policy from `HEAD_SHA` (extracted with `git archive`, not taken from the checked-out merge commit). The committee evidence is bound to `HEAD_SHA`. The synthetic merge commit (`GITHUB_SHA`) is never used as either; `qa` may still test it. T01 names A1 by its full 40-character SHA | T17 |
| C2 | Capture the pre-A2 configuration | Before the first settings change, the owner records the current value of every row of §3.3.1 (rulesets, merge methods, Actions permissions, Dependabot, CodeRabbit, push protection) next to its target and, after the change, its observed value. Rollback restores that captured configuration without removing any pre-existing ruleset or security control, and **disables** the A2 ruleset rather than deleting it | T22 (the capture exists before the first change) |
| C3 | Caller-generated probe id | `gov.sh`, through the new `scripts/gov_probe.py` (standard library), generates the `probe_id`, calls `GOV_OBS_CHECK [ARGS] --probe-id <uuid>` under an outer timeout of 75 s (configurable), and accepts success only with exit 0 **and** the exact line `event=governance_probe result=found probe_id=<the same uuid>` | T11 cases: expected id → pass; other valid id, stale success line, invalid id, non-zero exit, hung command → refused |
| C4 | Stale evidence after a base update | G5 already binds the evidence to `reviewed_base_sha` and `reviewed_head_sha`; a test reuses an evidence block after the base and head move | T18 |
| C5 | Expected failures and PR verdicts | `Test failed` is an **unexpected** failure of a required check, a post-merge proof or an acceptance criterion; an outstanding committee review, an expected missing-evidence failure or a planned negative test does not trigger it. Plan `REJECTED`/`INCONCLUSIVE` → In specification; PR `REJECTED` needing a correction → In progress; PR `INCONCLUSIVE` needing evidence → stays In testing; owner abandonment → Rejected. The WIP reading of A0010 invariant 4 is an operational precision of the workflow | `STORY_WORKFLOW.md` |
| C6 | Sanitised public evidence | Evidence in issue #4 is limited to what proves compliance: ruleset name and id, normative values, test results, links to public runs. Raw exports and detailed operational output stay private (owner's records, not the repository or the public issue). The tracker receives identifiers and links only (A0011), not a mirror of the comment | §3.3.7 as amended |
| C7 | Rulesets on GitHub Free | Confirmed (fact 9); operational proof kept | The ruleset exists |
| C8 | Editorial | The evaluator timeout has an initial configurable value (120 s); the empty bypass list does not remove the owner's administrative power to edit the ruleset (stated in `GITHUB_SETUP.md`); A1's state list is described as partly different from the tracker's, not as non-existent; the complementary PR of §3.3.7 belongs to A2 and conditions its closure; CodeRabbit unavailable is recorded and the installation exit criterion is then waived by the owner only; the probe tooling's availability is checked before implementation of §3.3.5 | Documents |
| C9 | Summary failure | A failure to write the step summary does not change the gate's exit code | T21 |

---

## Verdict

**Verdict**: `PASSED` · **Date**: 2026-12-23 · **Committee session**: none — owner review · **Meeting**: none

**Blockers**: none. Revision 1 was `REJECTED` by the owner's review (B1, B2, Q2), corrected in revision 2 (§12).

**Owner decision**: revision 2 approved by the owner's second review on 2026-12-23, with the conditions of §13 carried out during implementation; no committee `plan_review`. Story closure remains subject to the acceptance tests.

**Waiver**: none.
