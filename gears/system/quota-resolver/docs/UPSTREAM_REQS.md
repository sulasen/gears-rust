<!-- CONFLUENCE_TITLE: [Quota Resolver]: Upstream Requirements -->

# UPSTREAM_REQS — Quota Resolver

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `api-monetization` (requested `p1`)

> The gear **MUST** accept a lease that holds an amount of one metric and, in the same all-or-nothing decision, requires a second metric's remaining amount to be above zero without charging it.

- Source: `api-monetization/docs/ADR/0010-cpt-app-api-monetization-adr-two-step-admission.md`

### From `automation-hub` (requested `p1`)

> The gear **MUST** let a principal read the quota state of every subject it is mapped to, not only one.

- Source: `automation-hub/docs/ADR/0005-cpt-app-automation-hub-adr-team-budget-bridge.md`
