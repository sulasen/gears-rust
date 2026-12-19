<!-- CONFLUENCE_TITLE: [Mini Chat]: Upstream Requirements -->

# UPSTREAM_REQS — Mini Chat

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `ai-app-builder` (requested `p1`)

> The gear **MUST** resolve models from the tenant's `model-registry` catalog. It **MUST** report usage to `system.usage-collector` against the tenant budget. It **MUST** offer structured output. It **MUST** let an authorized gear read a chat's transcript and attachments.

- Source: `ai-app-builder/docs/ADR/0015-cpt-app-ai-app-builder-adr-mini-chat-builder-assistant.md`

### From `corporate-lms` (requested `p1`)

> The gear **MUST** offer a tenant-scoped, read-only retrieval corpus that many users' chats reference without copying, not bound by the per-chat document and size caps. Retrieval **MUST** be scoped to selected attachments, and a deleted document **MUST** be excluded immediately.

- Source: `corporate-lms/docs/ADR/0006-cpt-app-corporate-lms-adr-bounded-tutor-kit.md`

> The gear **MUST** take its model catalog from `model-registry`, charge credits through `quota-enforcement` on the subjects the caller names, gate features per licensed feature through `license-resolver`, report usage to the platform, and hard-delete a chat and its provider files within a bounded window.

- Source: `corporate-lms/docs/ADR/0007-cpt-app-corporate-lms-adr-mini-chat-policy-bridge.md`

### From `helpdesk` (requested `p1`)

> The gear **MUST** offer a retrieval scope beyond one chat: a tenant or workspace index over documents the consumer registers. Alternatively, the gear **MAY** expose retrieval as a service that returns ranked passages with source ids under the caller's authorization. Until the gear offers it, v1 uses `mini-chat` only for a single agent's private document Q&A.

- Source: `helpdesk/docs/ADR/0003-cpt-app-helpdesk-adr-search-index-retrieval.md`

### From `hr-people` (requested `p1`)

> The gear **MUST** offer a tenant-scoped retrieval scope over documents an app owns, independent of any single chat, with section-level chunks and a metadata filter that **MUST** support at least an audience filter, applied before ranking.

- Source: `hr-people/docs/ADR/0007-cpt-app-hr-people-adr-app-policy-retrieval.md`

### From `hr-people` (requested `p2`)

> The gear **MUST** read its model catalog from `model-registry`, report usage to the platform's quota and usage contracts, and offer a hard purge that excludes a deleted attachment from retrieval immediately.

- Source: `hr-people/docs/ADR/0014-cpt-app-hr-people-adr-mini-chat-personal-documents-only.md`

### From `knowledge-assistant` (requested `p1`)

> The gear **MUST** resolve models from `model-registry`. It **MUST** enforce credits through `quota-enforcement` with caller-supplied subjects. It **MUST** report usage to `usage-collector`. It **MUST** gate models by a license contract. It **MUST** exclude a deleted attachment from retrieval within the provider cleanup window.

- Source: `knowledge-assistant/docs/ADR/0006-cpt-app-knowledge-assistant-adr-file-chat-standard-tier.md`
