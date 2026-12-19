<!-- CONFLUENCE_TITLE: [Model Registry]: Upstream Requirements -->

# UPSTREAM_REQS — Model Registry

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `ai-app-builder` (requested `p1`)

> The gear **MUST** allow several credential references per provider with a selection policy (balancing and failover). The gear **MUST** allow per-tenant capability overrides on an inherited model without copying it.

- Source: `ai-app-builder/docs/ADR/0013-cpt-app-ai-app-builder-adr-one-credential-per-provider.md`

### From `automation-hub` (requested `p2`)

> The gear **MUST** default a model created without a state to `pending`. It **MUST** separate the approve permission from the create permission.

- Source: `automation-hub/docs/ADR/0011-cpt-app-automation-hub-adr-ai-attribution-bridge.md`

### From `helpdesk` (requested `p1`)

> The gear **MUST** let a descendant tenant restrict or disapprove an inherited model so that it is absent from the descendant's effective catalog while the rest of the inherited catalog stays inherited.

- Source: `helpdesk/docs/ADR/0010-cpt-app-helpdesk-adr-tenant-local-catalog.md`
