<!--
Title: type(STORY-ID): summary   (G1; labels docs, chore, trivial allow a title without a Story id)
Guardrails and path categories: .github/guardrails/policy.toml (do not copy them here).
-->

Story: <STORY-ID>
Closes #<n>
Plan: documentation/reviews/<plan dossier>.md

## Summary

<!-- What changes and why, in a few lines. -->

## Checks

- [ ] No test calls the real model API or needs a real key.
- [ ] `pre-commit run --all-files` and `python3 -m unittest discover -s scripts/tests -t .` pass locally.
- [ ] No host, key, cluster, namespace or private string (forbidden-strings check run).
- [ ] ADR changes update `documentation/adr/index.md` and `documentation/process/COMMITTEE_CONTEXT.md` (G4).

## Owner checklist for control files

<!-- Required when the PR changes .github/workflows/, .github/actions/, .github/guardrails/,
scripts/guardrails.py, scripts/guardrails_gate.py, scripts/hygiene.py, scripts/check_pins.py,
scripts/gov.sh or scripts/gov_probe.py (residual R10, documentation/process/GITHUB_SETUP.md).
Ticked by the owner before merging. Otherwise delete this section. -->

- [ ] The `guardrails` log shows `evaluation=applicable sha=<base SHA> outcome=PASS` and `evaluation=candidate sha=<head SHA> outcome=PASS`.
- [ ] The workflow diff neither removes nor weakens the gate step, its conditions or its trigger types.
- [ ] The three required checks are still reported by GitHub Actions under their names.
- [ ] The committee `pr_review` evidence block matches the current head.

## Dependencies

<!-- Required when pyproject.toml or uv.lock changes (G6): why, and the changelog of every LangChain or LangGraph package moved. Otherwise delete this section. -->

## Committee review

<!--
Required when a `sensitive` path changes (G5). Written by the committee-review skill;
only the dossier's verdict block may change after the reviewed commit.

```yaml
committee_review:
  session_id: "<8 hex>"
  review_type: pr_review
  story_id: <STORY-ID>
  reviewed_base_sha: "<40 hex>"
  reviewed_head_sha: "<40 hex>"
  dossier: documentation/reviews/<file>.md
  dossier_sha256: "<64 hex>"
  verdict: PASSED
  reviewed_at: "<ISO 8601, UTC>"
```
-->
