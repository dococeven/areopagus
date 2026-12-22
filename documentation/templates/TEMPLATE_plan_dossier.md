# Plan — `<STORY-ID>` — <title>

**Story**: `<STORY-ID>` (Epic <x> — <name>, Story <xn>) · **wp**: `wp#<n>` · **Issue**: #<n> · **Date**: YYYY-MM-DD · **Revision**: 1

> Self-contained and public: nothing that may not be sent to an external model provider (A0012 invariant 4). No host, cluster, registry, key, real prompt, personal data or content of another repository. Examples use `example.invalid`. Every departure is marked **[DEPARTURE Dn]** and listed in §10.
>
> **History.** <one line per revision: what changed and which sessions it answers>

## 1. Goal and scope

**Context** (for a reader without the repository): <2–4 sentences>.

**This Story**: <what it delivers>.

**In scope.**
- <item>

**Exit.** <observable exit criteria>

**Out of scope.**
- <item, and the Story that owns it>

**Carried obligations** (from `documentation/process/CLAUDE_CODE_SESSIONS.md`):
- [ ] <criterion>

## 2. Verified facts

**Confirmed (checked on YYYY-MM-DD):**
1. <fact, exact version, link>

**Assumed (not re-verified):**
- <assumption>

**Could not verify** (each with an owner Story and a stop rule):
- <item>

## 3. Approach

### 3.1 Order of work on the branch `<branch>`

1. <step>

### 3.2 File list

| File | Content |
|---|---|
| `<path>` | <content> |

### 3.3 Design details

<rules, schemas, tables>

## 4. ADR check

- **New or changed ADRs**: <ids, or none>
- **ADRs that apply**: <ids and how they are respected>

## 5. Dependencies

<runtime and development dependencies added, changed or removed, with versions and reasons; "none" if none. A change needs a `## Dependencies` section in the PR (G6) and, for the allowed list, an ADR (G4).>

## 6. Risks and rollback

| # | Risk | Mitigation |
|---|---|---|
| R1 | <risk> | <mitigation> |

**Rollback.** <how to undo>

## 7. Test plan

1. <committed tests: one negative and one positive control per rule>
2. <one-shot proofs, recorded in the PR>

No test calls the real model API or needs a real key.

## 8. Success criteria

- <criterion>

**Sensitive paths**: <yes/no — if yes, the PR needs a committee `pr_review` and the `committee_review` evidence block (G5)>.

## 9. Questions for the owner

| # | Question | Recommendation |
|---|---|---|
| Q1 | <question> | <recommendation> |

## 10. Departures

| # | Departure | Where |
|---|---|---|
| D1 | <departure> | <section> |

## 11. Question for the committee

<the explicit list of decisions to validate>

---

## Verdict

**Verdict**: `PASSED | REJECTED | INCONCLUSIVE` · **Date**: YYYY-MM-DD · **Committee session**: `<8 hex>` · **Meeting**: `meeting#<n>`

**Blockers**:

**Owner decision**:

**Waiver**:
