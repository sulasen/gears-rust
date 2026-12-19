<!-- CONFLUENCE_TITLE: [BSS Orders Changes]: Upstream Requirements -->

# UPSTREAM_REQS — BSS Orders Changes

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `subscription-billing` (requested `p1`)

> The gear **MUST** accept change orders that decrease a quantity or remove a component on one subscription, with an effective date of immediate or the current term end, and pass them to Subscriptions as one transactional intent.

- Source: `subscription-billing/docs/ADR/0002-cpt-app-subscription-billing-adr-end-of-term-decreases.md`
