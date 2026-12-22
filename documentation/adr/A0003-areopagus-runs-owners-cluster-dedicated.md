# A0003 — Areopagus runs on the owner's cluster in a dedicated, isolated namespace; egress only to DNS, the collector and the model API

**Status**: draft
**Date**: 2026-12-15
**Introduced by**: `CVN-N017-EA-S01`
**Supersedes**: none · **Superseded by**: none
**History**: New.

## Context

The owner's cluster provides public HTTPS, certificates and the observability chain. It also runs other systems, and Areopagus is internet-facing and holds a paid key.

## Decision

- One Deployment, one replica, in a namespace used only by Areopagus.
- Default-deny NetworkPolicy, with egress restricted to the model API by the option chosen in Story C1 (framing §7.3).
- Generic Helm chart in this repository; private values elsewhere.
- Image built from a tagged commit outside this repository and pulled by digest.

## Invariants

1. The namespace is used by nothing else *(process: the isolation test record of the runbook)*.
2. Default-deny NetworkPolicy: ingress only from the ingress controller to the API port; egress only to cluster DNS, the collector's OTLP port, and the model API. The model-API rule is (a) an address-range rule limited to the provider's published ranges on TCP 443, or (b) the network plugin's FQDN policy, or (c) an in-namespace egress proxy with a one-host allow list. A rule allowing TCP 443 to any external address is not sufficient on its own. All other egress, to other namespaces, nodes and the cluster API, is denied. *(process: the runbook's isolation test proves each denial with positive controls before deployment.)*
3. Host restriction is also enforced in the application by `src/areopagus/egress/` (A0002), which refuses any host not on the compiled-in allow list. Libraries that open their own connections (LangSmith among them) are stopped by invariant 2, not by this one.
4. Pods: `automountServiceAccountToken: false`, non-root, read-only root filesystem, all capabilities dropped, `RuntimeDefault` seccomp, requests and limits, no host mounts. The database lives on a PersistentVolumeClaim.
5. Secrets are Kubernetes Secrets mounted as files. No secret value, host name, cluster name, registry or namespace of another system appears in this repository (CI: `secrets_scan`; *process*: forbidden-strings hook and owner review).
6. The chart is generic: host name, image digest, Secret names, collector address and bundle source are required values with no default.
7. No workflow of this repository builds or pushes an image. The image carries the OCI label `org.opencontainers.image.revision` with the tagged commit, `server_started` reports the same SHA, and the runbook records digest and tag together *(process: runbook record)*.
8. Only `/v1/*` is routed from the ingress; health endpoints are cluster-internal. FastAPI's generated `/openapi.json`, `/docs` and `/redoc` are disabled in the application (framing §4.1).
9. `deploy/` is a sensitive path (A0010 invariant 3, A0012 invariant 3).
10. The Deployment uses the `Recreate` strategy: the old pod stops before the new one starts, so the database never has two writers (A0017).
11. Backups (A0017 invariant 6) are written to a second PersistentVolumeClaim in the same namespace. The owner copies them off the cluster with their own credentials through the Kubernetes API; the pod needs no egress for backups.

## Alternatives rejected

Sharing a namespace with another system (a compromise of one exposes the other's secrets and egress); the generic "TCP 443 anywhere" egress rule alone (does not limit egress to the provider); serverless hosting (dossiers and key at a third party, no access to the observability chain).

## Consequences

Isolation is load-bearing and tested. The provider key sits at the cluster's hosting provider. The egress option depends on what the provider publishes and the plugin supports. Queries to cluster DNS remain a possible covert channel for code running in the pod; only this repository's pinned code runs there, and C1 prefers an FQDN policy or an egress proxy. Accepted and recorded in `SECURITY.md`. A rollout is a short outage (`Recreate`).

## Rollback

Delete the ingress route; scale to zero; revoke the provider key.

## References

- [ADR index](index.md)
- Design document `documentation/design/areopagus.md` (from Story A3)
- Plan dossier `documentation/reviews/2026-12-15-CVN-N017-EA-S01-bootstrap-plan.md`, Appendix A
