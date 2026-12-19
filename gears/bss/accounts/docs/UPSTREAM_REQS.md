<!-- CONFLUENCE_TITLE: [BSS Accounts]: Upstream Requirements -->

# UPSTREAM_REQS — BSS Accounts

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `b2b-commerce` (requested `p1`)

> The gear **MUST** hold a credit limit per billing account. It **MUST** answer whether a new obligation of a given amount fits within the limit given the account's open receivables.

- Source: `b2b-commerce/docs/ADR/0011-cpt-app-b2b-commerce-adr-credit-terms-payment-authorization.md`

### From `msp-cloud-portal` (requested `p1`)

> The gear **MUST** record prepaid or postpaid terms and a credit limit on a billing account and answer a funding check for a proposed obligation against them.

- Source: `msp-cloud-portal/docs/ADR/0002-cpt-app-msp-cloud-portal-adr-app-payment-ledger.md`
