<!-- CONFLUENCE_TITLE: [License Resolver]: Upstream Requirements -->

# UPSTREAM_REQS — License Resolver

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `api-monetization` (requested `p2`)

> `license-resolver` **MUST** name a backend plugin that serves grants applied by `bss.entitlements`, so that a commercial add-on becomes a licensed resource without app code.

- Source: `api-monetization/docs/ADR/0009-cpt-app-api-monetization-adr-license-grant-bridge.md`
