# A0004 — Caller authentication is mandatory; per-client keys, scopes and budgets; no code path issues keys

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New.

## Context

Every accepted request can spend the owner's money and read stored dossiers.

## Decision

- Each client has a key of the form `areo_<client id>_<secret>`. Only the SHA-256 of the full key is stored, in a client file mounted from a Secret.
- Each client entry records its scopes (`reviews:create`, `reviews:read`, `reviews:cancel`, `reviews:read_all`, `catalog:read`; `reviews:cancel` covers the client's own reviews only, and `reviews:read_all` gives no right to cancel), its daily budget, its rate limits and an enabled flag.
- No unauthenticated mode, no admin endpoint.

## Invariants

1. The server refuses to start if the client file is missing, invalid, or empty of enabled clients.
2. Keys have the form `areo_<client id>_<secret>`. The client id matches `[a-z0-9]{3,32}` (no underscore), so the key splits unambiguously at its first two underscores; the secret is 43 to 128 URL-safe characters. Keys are generated outside this repository by the owner's private generator, with at least 256 bits from a cryptographic generator *(process: generator and runbook in C1)*. The server checks what it can: at load, every stored hash is 64 lowercase hex characters and client ids are unique and well formed; at request, a malformed key is refused before hashing.
3. Every `/v1/*` request is authenticated and authorised before any other processing, in a global middleware that runs before routing, never as a per-route FastAPI `Depends`; failure returns 401 or 403 as `application/problem+json` with a stable code (`unauthenticated`, `forbidden`) and no other detail, built by the middleware itself because it runs before FastAPI's exception handlers, and emits `auth_refused`.
4. Comparison of key hashes is constant-time.
5. No HTTP path creates, rotates or reveals a key. Client changes are a Secret update: the server re-reads the client file when it changes, validates it, and applies it without restart; an invalid new file is refused with an event and the previous one stays in force.
6. A client sees only its own reviews unless it holds `reviews:read_all`.

## Alternatives rejected

One shared key (no revocation per caller, no per-caller budget); OAuth client credentials in v1 (requires an identity provider not yet chosen, framing Q4); an admin endpoint for keys (a code path that issues credentials); an API management gateway such as Apigee in front of the service, with authentication delegated to it (owner decision of 2026-12-22, framing §7.2). With the hosted variant, dossiers and client keys pass through a second third party before the pre-flight scan (A0015). The hybrid variant keeps its management plane at the vendor and is out of proportion with the volume. Neither replaces authentication in the application or per-review cost budgets (A0014).

## Consequences

Revocation takes effect when Kubernetes refreshes the mounted Secret, without an outage.

## Rollback

None for "mandatory"; changing the scheme is a superseding ADR.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
