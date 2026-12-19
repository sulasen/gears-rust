<!-- CONFLUENCE_TITLE: [AuthN Resolver]: Upstream Requirements -->

# UPSTREAM_REQS — AuthN Resolver

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `e-signature` (requested `p2`)

> The gear **MUST** support an external principal: a token issued by an authorized tenant service for a named external party (an email address), carrying the tenant, one resource scope and an expiry. The token **MUST** be revocable by its issuer. It **MUST** resolve to a `SecurityContext` with a distinct subject type that PDP policies can restrict and gear audits record.

- Source: `e-signature/docs/ADR/0002-cpt-app-e-signature-adr-link-token-recipients.md`

### From `product-analytics` (requested `p1`)

> The gear **MUST** authenticate a public, write-only ingestion credential bound to the tenant of one organization and to one project resource, verifiable without an identity-provider round trip, revocable, and rotatable with a configurable overlap during which both values are accepted.

- Source: `product-analytics/docs/ADR/0001-cpt-app-product-analytics-adr-capture-token-gateway.md`
