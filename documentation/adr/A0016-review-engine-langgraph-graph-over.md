# A0016 — The review engine is a LangGraph graph over LangChain chat models; nodes are this repository's code; LangSmith only disabled, no LangGraph Platform, no tools for experts

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New (framing revision 2, owner decision of 2026-12-22).

## Context

The owner chose LangGraph to orchestrate the panel and the LangChain stack for model calls. LangGraph brings fan-out, bounded concurrency, typed state and conditional routing. The LangChain ecosystem also brings things that would break Areopagus's other decisions:
- hosted tracing (LangSmith), which would send dossiers to a third party;
- a hosted runtime (LangGraph Platform / LangSmith Deployment, where tracing is on by default);
- prebuilt agents and tool-calling loops, which an artifact could manipulate;
- checkpoints that resume runs.

## Decision

- `src/areopagus/engine/` holds one compiled `StateGraph` with a typed state: `gate → expert × N (Send) → screen → gate → consolidate → screen → verdict → record` (framing §5.6). `screen` nodes validate and scan model outputs (A0015 invariant 10) and make no model call.
- Each node is a function of this repository. Model nodes make exactly one `ChatAnthropic` call (A0002). A fallback model declared by the panel is its own node, reached through a gate.
- LangGraph and LangChain run as libraries inside the Areopagus process, with no hosted LangChain service.

## Invariants

1. No prebuilt agent (`create_react_agent`, `create_agent` or similar), no `ToolNode`, no `bind_tools` on an expert or consolidator model, no third-party subgraph. Experts have no tools. Structured output uses the provider's native structured-output parameter, not a forced tool call; if the pinned `langchain-anthropic` cannot do that, B2 stops (plan §2).
2. The `verdict`, `gate` and `screen` nodes make no model call. Only the `verdict` node writes the verdict (A0014).
3. Every model node, fallback nodes included, is preceded by a `gate` that reserves the budget (A0014 invariant 3) and checks the observability state (A0013 invariant 2). It routes to `record` with a failure code instead of starting the call.
4. Concurrency of expert nodes is bounded by the run's `max_concurrency`, set from configuration.
5. No checkpointer in v1 (framing Q13). If one is added by a later ADR, it never resumes a run automatically (A0007 invariant 5). It holds no data that the review store does not hold.
6. No LangGraph `interrupt` and no human-in-the-loop step inside a review.
7. LangSmith tracing is disabled in code: only `src/areopagus/observability/tracing_policy.py` imports `langsmith`, and only to disable tracing globally at start-up and to open the tracing-disabled context in which every graph run executes (plan §2 fact 7). The server refuses to start if any environment variable whose name starts with `LANGSMITH_`, `LANGCHAIN_`, `LANGGRAPH_` or `ANTHROPIC_` is set. The model client's `httpx` transport is built with `trust_env=False`. No LangSmith key exists for this service.
8. Not used anywhere, in deployment or in development: LangGraph Platform, LangSmith Deployment, LangGraph Server, LangGraph Studio, `langgraph-cli`.
9. The graph's structure (nodes and edges) is covered by a unit test. Any change to it is a change to `src/areopagus/engine/`, which is a sensitive path (A0012 invariant 3).
10. A contract test runs a full review on the fake model server and asserts that the process opened connections to no host other than the fake provider.
11. No node raises. A provider error, refusal, timeout or invalid output in a model node, and any error in a gate, screen or verdict node, becomes a typed failure in the state routed to `record`; one failing expert of a `Send` fan-out does not abort the run. **`record` is terminal**: its own failure never routes back to it. If durable recording fails, the run stops, the service stops admitting reviews (503 `store_unavailable`, A0017 invariant 7), open reservations stay held, and recovery follows the store reconciliation procedure of the runbook. A cancellation stops the run between nodes. Tests fail each node in turn, including `record`.

## Alternatives rejected

- The official SDK with a hand-written `asyncio` orchestration (revision 1; set aside by the owner).
- LangChain's prebuilt agents (unbounded loops and tool calls driven by an untrusted artifact).
- LangSmith for tracing (a third party receives dossiers; the observability chain is A0013's).
- LangGraph Platform for hosting (dossiers and key off the owner's cluster, tracing on by default).

## Consequences

- A larger dependency tree, pinned and audited (A0006).
- Fast upstream releases make updates more frequent.
- The graph is readable as a diagram, and the expert fan-out is not hand-written.
- `langsmith` is installed because `langchain-core` depends on it; it is used only to disable tracing.

## Rollback

Superseding ADR. The node functions are plain Python, so they can be rewired with `asyncio` without a change in behaviour.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
