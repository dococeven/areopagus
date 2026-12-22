# A0002 — Areopagus is an API service; its only outbound dependency is the model provider's API, reached through `langchain-anthropic` and the provider's official SDK

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New. Revised on 2026-12-22 after the owner's decision for the LangChain stack (framing revision 2).

## Context

The service sends dossiers to a paid model API. Every additional outbound destination widens what can leak, and every additional library widens what can be compromised. The owner chose the LangChain stack for model calls. LangChain's Anthropic integration runs on the provider's official Python SDK.

## Decision

Areopagus is an HTTP API (`/v1/`). Its only outbound application traffic is HTTPS to one model provider's API. It goes through `ChatAnthropic` from `langchain-anthropic`, built in `src/areopagus/model/` on the provider's official `anthropic` SDK and the allowed-host transport of `src/areopagus/egress/`. Areopagus fetches nothing on behalf of callers.

## Invariants

1. Only `src/areopagus/model/` imports `langchain_anthropic` or `anthropic`. The rest of the code receives a chat model already built.
2. `langchain-anthropic` is the only LangChain model integration. No `init_chat_model` with a provider chosen at run time, no `langchain-community` integration, no third-party router library or service.
3. No request field is interpreted as a URL, repository or file to fetch.
4. The provider credential is read from its mounted file and passed to the client in code. It is sent as a header by the SDK, never in a URL, and never placed in an environment variable that LangChain reads implicitly.
5. *(process: the plan's verified facts)* Every provider fact relied on (models, parameters, structured outputs, caching, pricing) is cited with the date checked, in the plan of the Story that uses it. Each fact is cited twice: from the provider's documentation, and from the LangChain documentation of the pinned `langchain-anthropic` version, which may expose it differently.
6. No MCP endpoint is served by this repository; the MCP layer is a client of this API (framing Q7).
7. The client sets `max_retries=0` and is built on the `httpx` client of `src/areopagus/egress/` (A0003 invariant 3). If the pinned `langchain-anthropic` cannot take that client, B2 stops (plan §2).

## Alternatives rejected

The official SDK alone without LangChain (revision 1 of the framing; set aside by the owner in favour of LangGraph and LangChain); a multi-provider router (third-party code holding the key, many egress destinations); hand-written HTTP to the provider; an `/mcp` endpoint in the service (second protocol surface next to a paid key).

## Consequences

Small, auditable egress, but a larger dependency tree between the code and the provider. A behaviour of the provider is only usable once `langchain-anthropic` exposes it. A second provider needs a superseding ADR, even though LangChain makes it easy to code.

## Rollback

Superseding ADR naming the second provider and its egress control.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
