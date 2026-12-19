<!-- CONFLUENCE_TITLE: [BSS Products]: Upstream Requirements -->

# UPSTREAM_REQS — BSS Products

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `b2b-commerce` (requested `p2`)

> The gear **MUST** accept a batch of SKU drafts and changes keyed by supplier and supplier article number in one call, and **MUST** return a per-item outcome of `created`, `unchanged` or `failed`. The gear **MAY** submit the batch as approval units.

- Source: `b2b-commerce/docs/ADR/0005-cpt-app-b2b-commerce-adr-app-catalog-import.md`

> The gear **MUST** support a product entity that groups SKUs as variants by option values and carries typed attribute values and display fields, outside the approval path of billing descriptors.

- Source: `b2b-commerce/docs/ADR/0007-cpt-app-b2b-commerce-adr-product-content-outside-products.md`

### From `b2b-commerce` (requested `p3`)

> The gear **MUST** support a nested category tree in which a SKU may belong to several categories.

- Source: `b2b-commerce/docs/ADR/0007-cpt-app-b2b-commerce-adr-product-content-outside-products.md`

### From `msp-cloud-portal` (requested `p1`)

> The gear **MUST** let a seller tenant reference a product published by an ancestor tenant in its own book without copying it. It **MUST** propagate the ancestor's retirement to that reference.

- Source: `msp-cloud-portal/docs/ADR/0004-cpt-app-msp-cloud-portal-adr-two-leg-resale.md`
