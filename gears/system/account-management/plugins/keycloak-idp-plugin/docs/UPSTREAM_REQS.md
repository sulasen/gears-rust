<!-- CONFLUENCE_TITLE: [Keycloak IdP Plugin]: Upstream Requirements -->

# UPSTREAM_REQS — Keycloak IdP Plugin

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `corporate-lms` (requested `p1`)

> The plugin **MUST** accept a batch of users for one tenant and provision them idempotently by normalized e-mail (lower-cased and trimmed), so two rows with the same normalized e-mail produce one user. The plugin **MUST** support a dry run, return a result per row, and list a tenant's users without truncation.

- Source: `corporate-lms/docs/ADR/0001-cpt-app-corporate-lms-adr-bulk-roster-import.md`

### From `hr-people` (requested `p1`)

> The plugin **MUST** map the suspended state to a disabled Keycloak user and expose a revocation signal that the OIDC authentication plugin can honour before the access token expires.

- Source: `hr-people/docs/ADR/0003-cpt-app-hr-people-adr-delete-identity-on-exit.md`
