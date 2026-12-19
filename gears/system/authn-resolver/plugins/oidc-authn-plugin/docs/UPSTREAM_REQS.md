<!-- CONFLUENCE_TITLE: [OIDC AuthN Plugin]: Upstream Requirements -->

# UPSTREAM_REQS — OIDC AuthN Plugin

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `corporate-lms` (requested `p1`)

> The plugin **MUST** support per-tenant issuer configuration, so that a tenant can trust an additional issuer whose tokens are accepted for that tenant only.

- Source: `corporate-lms/docs/ADR/0002-cpt-app-corporate-lms-adr-partner-staff-in-company-idp.md`
