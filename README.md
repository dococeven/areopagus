# Areopagus

Areopagus is an API-first review service. An authenticated client submits a self-contained dossier and an explicit question; a panel of LLM experts reviews it independently and a consolidator merges their findings. The verdict (`PASSED`, `REJECTED` or `INCONCLUSIVE`) is computed by code, never copied from a model, and every review is stored as an auditable record with its cost. Areopagus advises and never decides: its experts have no tools, it fetches nothing, and dossiers are checked for secrets before anything leaves its cluster.

**Status: governance only, no code yet.** The repository currently holds its process, ADRs, guardrails and CI; the application arrives in later Stories.

- [CLAUDE.md](CLAUDE.md) — environment, commands, architecture and rules
- [SECURITY.md](SECURITY.md) — reporting a vulnerability, threat model, accepted risks
- [Architecture decision records](documentation/adr/index.md)
- [Story workflow](documentation/process/STORY_WORKFLOW.md)

## License

[MIT](LICENSE)
