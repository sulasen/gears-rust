<!-- CONFLUENCE_TITLE: [License Enforcement]: Upstream Requirements -->

# UPSTREAM_REQS — License Enforcement

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `corporate-lms` (requested `p1`)

> The gear **MUST** support counted seat pools, an atomic transfer of a bound seat from one subject to another, and delegation of a share of a pack to a group inside the holder tenant, with the delegate's binds limited to its share.

- Source: `corporate-lms/docs/ADR/0009-cpt-app-corporate-lms-adr-app-seat-allocation.md`

### From `hr-people` (requested `p2`)

> The gear **MUST** expose, for a holder tenant, the count of bound and unbound grants per pack and per resource.

- Source: `hr-people/docs/ADR/0008-cpt-app-hr-people-adr-operator-issued-seat-packs.md`

### From `itsm-assets` (requested `p2`)

> The gear **MUST** list the subjects bound to grants for a resource, count bound and unbound grants per pack, and list grants expiring within a given window.

- Source: `itsm-assets/docs/ADR/0009-cpt-app-itsm-assets-adr-app-seat-ledger.md`

### From `subscription-billing` (requested `p1`)

> The gear **MUST** provide a commercial admission plugin that admits packs issued from `bss.entitlements` desired grant sets, replaces them on quantity change while preserving subject bindings, and restricts or recalls them on suspension or cancellation.

- Source: `subscription-billing/docs/ADR/0010-cpt-app-subscription-billing-adr-app-license-adapter.md`
