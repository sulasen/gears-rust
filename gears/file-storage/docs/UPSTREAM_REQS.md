<!-- CONFLUENCE_TITLE: [File Storage]: Upstream Requirements -->

# UPSTREAM_REQS — File Storage

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `ai-app-builder` (requested `p1`)

> The gear **MUST** offer a fetch-from-URL bounded by the policy the caller supplies, and store the fetched bytes as a file under the caller's tenant.

- Source: `ai-app-builder/docs/ADR/0012-cpt-app-ai-app-builder-adr-limited-ingestion-formats.md`

### From `app-hosting` (requested `p2`)

> The gear **MUST** be available in this gear set with tenant-scoped, appendable blobs. It **MUST** also offer (a) a per-object retention window and (b) ranged reads. This lets an app store logs without its own blob store.

- Source: `app-hosting/docs/ADR/0007-cpt-app-app-hosting-adr-app-log-store.md`

### From `automation-hub` (requested `p2`)

> The gear **MUST** enforce retention and cleanup at P1. It **MUST** deduplicate identical content.

- Source: `automation-hub/docs/ADR/0015-cpt-app-automation-hub-adr-app-size-caps.md`

### From `corporate-lms` (requested `p1`)

> The gear **MUST** enforce its stored retention rules. It **MUST** delete an owner's files when the owner is deleted.

- Source: `corporate-lms/docs/ADR/0013-cpt-app-corporate-lms-adr-app-deletion-saga.md`

### From `corporate-lms` (requested `p2`)

> The gear **MUST** enforce retention rules and list a tenant's files by custom metadata, beyond the owner and beyond 25 per page.

- Source: `corporate-lms/docs/ADR/0010-cpt-app-corporate-lms-adr-app-certificate-renderer.md`

### From `developer-portal` (requested `p2`)

> The gear **MUST** store binary docs assets and template files owned by an app service account inside a tenant. It **MUST** serve them to authorized readers by a reference that a `graph-storage` node can carry.

- Source: `developer-portal/docs/ADR/0012-cpt-app-developer-portal-adr-text-only-content.md`

### From `e-signature` (requested `p1`)

> The gear **MUST** provide external access grants. A grant names one immutable file version, an expiry, an optional use count and an optional client-address constraint. A grant is usable without a platform token. After the authorized issuer revokes it, the gear **MUST** mint no new URL. An issued URL **MUST** expire within 300 s. Every read under a grant is audited with the grant id and an issuer-supplied correlation id.

- Source: `e-signature/docs/ADR/0001-cpt-app-e-signature-adr-app-mediated-signer-access.md`

### From `e-signature` (requested `p2`)

> The gear **MUST** support a write-once lock on a file: set at upload or later and never removable before its retention date, it refuses re-binding, version deletion and file deletion for every actor until that date, and every refused attempt is audited.

- Source: `e-signature/docs/ADR/0004-cpt-app-e-signature-adr-app-owned-write-once-files.md`

> The gear **MUST** deliver `cpt-cf-file-storage-fr-audit-trail` end to end (outbox drained to a readable audit stream and to `event-broker`). It **MUST** deliver `cpt-cf-file-storage-fr-file-events` end to end. It **MUST** record every sidecar read made under a signed URL with the URL's issuer-supplied correlation id.

- Source: `e-signature/docs/ADR/0005-cpt-app-e-signature-adr-app-audit-of-file-operations.md`

### From `helpdesk` (requested `p2`)

> The gear **MUST** support per-tenant retention policies with a cleanup engine. It **MUST** hold legal-hold state that blocks deletion until released. It **MUST** audit every disposition.

- Source: `helpdesk/docs/ADR/0015-cpt-app-helpdesk-adr-app-retention-worker.md`

### From `helpdesk` (requested `p3`)

> The gear **MUST** decide whether external/anonymous access links are offered. If they are, it **MUST** scope each to one file, with an expiry and revocation.

- Source: `helpdesk/docs/ADR/0013-cpt-app-helpdesk-adr-authenticated-only.md`

### From `hr-people` (requested `p1`)

> The gear **MUST** enforce retention rules on stored files with a deletion worker, and **MUST** honour a legal hold that blocks deletion until it is released.

- Source: `hr-people/docs/ADR/0013-cpt-app-hr-people-adr-app-retention-worker.md`

### From `hr-people` (requested `p3`)

> The gear **MUST** offer a rendition contract that turns a stored template and structured data into a stored PDF file, recording the template version used.

- Source: `hr-people/docs/ADR/0010-cpt-app-hr-people-adr-app-letter-rendering.md`

### From `knowledge-assistant` (requested `p1`)

> The gear **MUST** offer a source-ingest contract: register an external source by kind with a `credstore` credential reference and `oagw` egress. It **MUST** sync its items incrementally from a cursor. It **MUST** report additions, changes and deletions. It **MUST** return each item's container ACL.

- Source: `knowledge-assistant/docs/ADR/0001-cpt-app-knowledge-assistant-adr-app-source-connectors.md`

### From `knowledge-assistant` (requested `p2`)

> The gear **MUST** expose per-file sharing grants as a readable ACL that a retrieval layer can apply.

- Source: `knowledge-assistant/docs/ADR/0002-cpt-app-knowledge-assistant-adr-container-level-acl.md`
