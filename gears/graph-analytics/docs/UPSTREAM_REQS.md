<!-- CONFLUENCE_TITLE: [Graph Analytics]: Upstream Requirements -->

# UPSTREAM_REQS — Graph Analytics

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `crm` (requested `p1`)

> The gear **MUST** accept edge weights from a declared payload attribute and a time window over a declared timestamp attribute when computing centrality, keeping the determinism contract.

- Source: `crm/docs/ADR/0012-cpt-app-crm-adr-app-key-account-score.md`

### From `developer-portal` (requested `p2`)

> The gear **MUST** compute metrics over a caller-defined subgraph — a node set selected by type and attribute, or a partition such as a label. It **MUST** key the result to that scope and the graph revision.

- Source: `developer-portal/docs/ADR/0005-cpt-app-developer-portal-adr-tenant-wide-analytics-with-app-join.md`

### From `itsm-assets` (requested `p2`)

> The gear **MUST** accept an analytics job scoped to a subgraph selected by a node attribute or label (such as a site) inside one tenant. The gear **MUST** key its metrics cache by that scope as well as tenant and revision.

- Source: `itsm-assets/docs/ADR/0007-cpt-app-itsm-assets-adr-app-site-criticality.md`

### From `knowledge-assistant` (requested `p2`)

> The gear **MUST** accept a job scoped to an induced, authorized subgraph — a set of types or labels the caller is authorized to read — with that scope in its cache identity. It **MUST** return deterministic metrics for the job.

- Source: `knowledge-assistant/docs/ADR/0010-cpt-app-knowledge-assistant-adr-tenant-wide-analytics.md`
