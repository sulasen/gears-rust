<!-- CONFLUENCE_TITLE: [Vault Credstore Plugin]: Upstream Requirements -->

# UPSTREAM_REQS — Vault Credstore Plugin

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `e-signature` (requested `p2`)

> The plugin **MUST** be able to back non-exportable key credentials with a transit-style engine that signs inside Vault.

- Source: `e-signature/docs/ADR/0003-cpt-app-e-signature-adr-in-memory-sealing-key.md`
