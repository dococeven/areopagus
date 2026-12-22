# PR review — `<STORY-ID>` — PR #<n> — <title>

**Story**: `<STORY-ID>` · **PR**: #<n> · **Plan**: `documentation/reviews/<plan file>.md` · **Date**: YYYY-MM-DD
**Reviewed base**: `<40 hex>` · **Reviewed head**: `<40 hex>` (the PR head commit, not the synthetic merge commit)

> Self-contained and public (A0012 invariant 4). The text above `## Verdict` is digested into the `committee_review` evidence block (`dossier_sha256`): after the review, only the verdict block may change. Any other change, a new commit, a merge from the base branch or a rebase invalidates the evidence and needs a new review.

## 1. What changed

<summary of the diff, by area; why>

## 2. Sensitive paths touched

<the `sensitive` paths of `.github/guardrails/policy.toml` that this PR changes, and the controls each one carries>

## 3. Conformance to the plan

| Plan item | Where in the diff | Status |
|---|---|---|
| <item> | `<path>` | done / departed (see §5) |

## 4. Tests and evidence

- CI: `guardrails`, `repo-hygiene`, `qa` — <results, run links>
- Negative and positive controls: <results>
- Carried obligations met: <list>

No test calls the real model API or needs a real key.

## 5. Departures from the plan

<none, or each departure with its reason>

## 6. The diff

```diff
<the diff, or the relevant parts with file headers; no secret, host or private string>
```

## 7. Question for the committee

<the explicit list of decisions to validate>

---

## Verdict

**Verdict**: `PASSED | REJECTED | INCONCLUSIVE` · **Date**: YYYY-MM-DD · **Committee session**: `<8 hex>` · **Meeting**: `meeting#<n>`

**Blockers**:

**Owner decision**:

**Waiver**:
