<!-- CONFLUENCE_TITLE: [Graph Storage]: Upstream Requirements -->

# UPSTREAM_REQS — Graph Storage

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `ai-app-builder` (requested `p1`)

> The gear **MUST** deliver `cpt-cf-graph-storage-fr-content-chunking`: configurable chunk size and overlap, parent–child chunks, one embedding per chunk, and passage-level hits with snippets in lexical, vector and hybrid search.

- Source: `ai-app-builder/docs/ADR/0003-cpt-app-ai-app-builder-adr-app-side-chunking.md`

> The gear **MUST** filter lexical, vector and hybrid search by declared payload attributes and labels before ranking, with `total` reflecting the filter. The gear **MUST** let a tenant partition retrieval beyond its type budget (deliver `cpt-cf-graph-storage-fr-labels`).

- Source: `ai-app-builder/docs/ADR/0004-cpt-app-ai-app-builder-adr-per-dataset-graph-types.md`

> The gear **MUST** deliver `cpt-cf-graph-storage-fr-tenant-offboarding`: removing all nodes, edges and types of a tenant with a completion record.

- Source: `ai-app-builder/docs/ADR/0014-cpt-app-ai-app-builder-adr-app-deletion-saga.md`

### From `developer-portal` (requested `p1`)

> The gear **MUST** filter search, projections, counts and traversals by a caller-supplied sub-tenant scope (the `graph-storage` labels partition; no other attribute is accepted for v1). The filter **MUST** be applied before ranking, truncation and counting.

- Source: `developer-portal/docs/ADR/0002-cpt-app-developer-portal-adr-app-team-visibility-filter.md`

> The gear **MUST** chunk a node's text content deterministically. It **MUST** embed and index each chunk. It **MUST** return chunk hits with the parent node key and the chunk's character offsets.

- Source: `developer-portal/docs/ADR/0003-cpt-app-developer-portal-adr-document-level-runbook-index.md`

> The gear **MUST** accept a payload-attribute filter over declared index paths on lexical, vector and hybrid search, applied before ranking, truncation and counting.

- Source: `developer-portal/docs/ADR/0004-cpt-app-developer-portal-adr-projection-scoped-search.md`

### From `itsm-assets` (requested `p1`)

> The gear **MUST** provide a partition finer than the tenant (labels) that callers can be authorized on and that search and traversal accept as a predicate, with filtered items invisible in counts and truncation flags.

- Source: `itsm-assets/docs/ADR/0008-cpt-app-itsm-assets-adr-app-site-filter.md`

### From `itsm-assets` (requested `p2`)

> The gear **MUST** offboard a tenant: remove its nodes, edges and types. It **MUST** acknowledge completion.

- Source: `itsm-assets/docs/ADR/0013-cpt-app-itsm-assets-adr-app-deletion-saga.md`

### From `knowledge-assistant` (requested `p1`)

> The gear **MUST** accept a per-node access predicate — an ACL principal set, or a label bound to an authorization group — and apply it inside every search arm, traversal and projection before ranks, counts and truncation flags are computed.

- Source: `knowledge-assistant/docs/ADR/0002-cpt-app-knowledge-assistant-adr-container-level-acl.md`

> The gear **MUST** deliver `cpt-cf-graph-storage-fr-content-chunking` (graph-storage PRD, P2). It **MUST** extend the FR with exact character offsets for each chunk. It **MUST** fold chunk hits to their node with the matching chunk's offsets in lexical, vector and hybrid search.

- Source: `knowledge-assistant/docs/ADR/0003-cpt-app-knowledge-assistant-adr-app-side-chunking.md`

> The gear **MUST** provide a security partition finer than the tenant — labels or namespaces — that the PDP can authorize per value. Every search arm, traversal and projection **MUST** filter on that partition within one query, so a caller with N permitted partitions issues one query, not N.

- Source: `knowledge-assistant/docs/ADR/0004-cpt-app-knowledge-assistant-adr-per-space-graph-types.md`

> The gear **MUST** bind continuation tokens to the graph revision of the first page and serve later pages from that revision, or reject the token with a typed revision-changed error.

- Source: `knowledge-assistant/docs/ADR/0007-cpt-app-knowledge-assistant-adr-revision-restart-pagination.md`

> The gear **MUST** obtain its embedding provider credential from `credstore`. It **MUST** route embedding calls through `oagw` or `llm-gateway`. It **MUST** report embedding usage per tenant to `usage-collector`.

- Source: `knowledge-assistant/docs/ADR/0008-cpt-app-knowledge-assistant-adr-embedding-cost-outside-budgets.md`
