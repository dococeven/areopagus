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
