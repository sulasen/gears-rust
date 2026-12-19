<!-- CONFLUENCE_TITLE: [BSS Approvals]: Upstream Requirements -->

# UPSTREAM_REQS — BSS Approvals

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `api-monetization` (requested `p2`)

> `bss.approvals` **MUST** accept order and change-order approval units from the Orders gears as a source. Each unit **MUST** carry the delta total and the policy that required approval. A pending change order **MUST** appear in the same queue as price and SKU units.

- Source: `api-monetization/docs/ADR/0014-cpt-app-api-monetization-adr-change-order-approval-threshold.md`

### From `crm` (requested `p1`)

> The inbox **MUST** accept approval items from sources outside the BSS gear set through a published contract, and **MUST** let one decision vote several linked units together.

- Source: `crm/docs/ADR/0004-cpt-app-crm-adr-merged-approval-queue.md`

### From `subscription-billing` (requested `p1`)

> `bss.approvals` **MUST** carry order approval units from `bss.orders-workflow` as an inbox source, with the same `page`, `counts`, `get` and `vote` semantics as pricing and products units. The app's policy service **MUST** answer `OrderApprovalRequest`.

- Source: `subscription-billing/docs/ADR/0012-cpt-app-subscription-billing-adr-app-order-approval-source.md`
