<!-- CONFLUENCE_TITLE: [SRR RDB Plugin]: Upstream Requirements -->

# UPSTREAM_REQS — SRR RDB Plugin

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `automation-hub` (requested `p2`)

> The plugin **MUST** declare its search and versioning capabilities per resource type. It **MUST** implement them once the gear defines the contract.

- Source: `automation-hub/docs/ADR/0002-cpt-app-automation-hub-adr-app-version-store.md`

### From `corporate-lms` (requested `p1`)

> The plugin **MUST** implement payload search for the registry's search contract.

- Source: `corporate-lms/docs/ADR/0005-cpt-app-corporate-lms-adr-app-search-index.md`

### From `helpdesk` (requested `p2`)

> The plugin **MUST** declare and, when enabled, implement payload search support for the relational backend.

- Source: `helpdesk/docs/ADR/0002-cpt-app-helpdesk-adr-app-search-index.md`
