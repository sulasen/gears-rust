<!-- CONFLUENCE_TITLE: [Simple Resource Registry]: Upstream Requirements -->

# UPSTREAM_REQS — Simple Resource Registry

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `automation-hub` (requested `p1`)

> The gear **MUST** keep immutable versions of a resource with an addressable current-version pointer. It **MUST** accept conditional updates (ETag / If-Match) that reject a stale write. It **MUST** record typed relationships between resources. It **MUST** provide search over the resource name and tags.

- Source: `automation-hub/docs/ADR/0002-cpt-app-automation-hub-adr-app-version-store.md`

### From `b2b-commerce` (requested `p1`)

> The gear **MUST** support conditional update and delete by resource version (ETag and `If-Match`), refusing a stale write with 412.

- Source: `b2b-commerce/docs/ADR/0013-cpt-app-b2b-commerce-adr-locked-stock-updates.md`

### From `b2b-commerce` (requested `p2`)

> The gear **MUST** support filtering on declared payload fields of a resource type.

- Source: `b2b-commerce/docs/ADR/0013-cpt-app-b2b-commerce-adr-locked-stock-updates.md`

### From `corporate-lms` (requested `p1`)

> The gear **MUST** support typed parent–child relations between resources with ordered children, list a resource's children by relation, and keep an immutable version history per resource.

- Source: `corporate-lms/docs/ADR/0003-cpt-app-corporate-lms-adr-flat-registry-payload-relations.md`

> The gear **MUST** search declared payload fields of a resource type within a tenant, combined with envelope filters. It **MUST** page beyond 1,000 rows with a stable cursor.

- Source: `corporate-lms/docs/ADR/0005-cpt-app-corporate-lms-adr-app-search-index.md`

### From `corporate-lms` (requested `p2`)

> The gear **MUST** support typed relations between resources and declared aggregates (sum, mean, weighted mean) over related resources, recomputed when a member changes.

- Source: `corporate-lms/docs/ADR/0015-cpt-app-corporate-lms-adr-app-gradebook-completion-engine.md`

### From `crm` (requested `p1`)

> `simple-resource-registry` **MUST** support OData `$filter` and `$orderby` over payload paths a resource type declares as indexed, with bounded counts, and a text search over declared string paths (`cpt-cf-srr-fr-odata-schema-fields`, `cpt-cf-srr-fr-search-api`). `simple-resource-registry` **MUST** publish one record event per create, update and delete carrying the record revision, so the app's projector stays current and can detect a lost event.

- Source: `crm/docs/ADR/0008-cpt-app-crm-adr-graph-read-model-for-views.md`

### From `e-signature` (requested `p1`)

> The gear **MUST** provide conditional update (`If-Match` on a resource version returned by every read), **MUST** guarantee that a create with a caller-supplied id that already exists is refused with a typed conflict for the lifetime of the resource, and **MUST** support a write-once flag on a resource type that refuses update and delete except by retention purge.

- Source: `e-signature/docs/ADR/0006-cpt-app-e-signature-adr-append-only-envelope-actions.md`

### From `e-signature` (requested `p2`)

> The gear **MUST** support equality and `in` filters and ordering on payload fields that the resource type's schema declares as indexed, under the same tenant, type and owner filters as schema fields.

- Source: `e-signature/docs/ADR/0007-cpt-app-e-signature-adr-app-side-envelope-filtering.md`

### From `helpdesk` (requested `p1`)

> `simple-resource-registry` **MUST** offer full-text search over declared payload fields of a resource type, ranked with snippets, scoped to the caller's readable tenants including descendants (one tenant is one organization here), or **MUST** document a supported external index contract fed by its notification events. `simple-resource-registry` and `chat-engine` **MUST** publish ticket-payload and message events respectively, each with a stated delivery guarantee, so the app's index can stay fresh.

- Source: `helpdesk/docs/ADR/0002-cpt-app-helpdesk-adr-app-search-index.md`

> The gear **MUST** let a resource owned by an ancestor tenant be marked shared or published so that descendant tenants can read it, with unpublish taking effect within a bounded delay and only the current version served.

- Source: `helpdesk/docs/ADR/0007-cpt-app-helpdesk-adr-kb-replication.md`

> The gear **MUST** offer optimistic concurrency on update. If the version or ETag does not match the stored one, the gear **MUST** reject the write. The caller **MUST** be able to tell the conflict apart from every other failure. The gear **MUST** offer a relation type between resources that is readable from both ends.

- Source: `helpdesk/docs/ADR/0011-cpt-app-helpdesk-adr-ticket-write-lock.md`

### From `hr-people` (requested `p1`)

> The gear **MUST** support typed references between resources of registered types. It **MUST** keep an append-only change history per resource. It **MUST** enforce a version precondition (ETag / `If-Match`) that rejects an update made against a stale version.

- Source: `hr-people/docs/ADR/0001-cpt-app-hr-people-adr-app-employment-model.md`

> The gear **MUST** support filtering and text search over declared payload fields of a registered type, within the caller's tenant, with stable paging.

- Source: `hr-people/docs/ADR/0005-cpt-app-hr-people-adr-app-directory-index.md`

> The gear **MUST** support a typed relation between resources (for example `reports_to`) with cycle rejection. It **MUST** support ancestor and descendant traversal to depth 10. It **MUST** return one revision identifier that identifies a consistent snapshot of the relation.

- Source: `hr-people/docs/ADR/0006-cpt-app-hr-people-adr-app-reporting-line-closure.md`

### From `itsm-assets` (requested `p2`)

> The gear **MUST** filter and order on payload fields that a type declares as indexed, and offer text search on the relational backend.

- Source: `itsm-assets/docs/ADR/0014-cpt-app-itsm-assets-adr-graph-as-search-index.md`
