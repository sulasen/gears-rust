<!-- CONFLUENCE_TITLE: [BSS Contracts]: Upstream Requirements -->

# UPSTREAM_REQS — BSS Contracts

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `b2b-commerce` (requested `p1`)

> The gear **MUST** expose a versioned contract read and write interface, the party-eligibility predicate and the contract event set as public contracts with stated latency, so that order capture and price publication can call them.

- Source: `b2b-commerce/docs/ADR/0004-cpt-app-b2b-commerce-adr-contract-terms-adapter.md`

### From `b2b-commerce` (requested `p2`)

> The gear **MUST** publish override windows in a form that `bss.pricing` can consume as a customer book, so negotiated prices reach price resolution without an app-side publisher.

- Source: `b2b-commerce/docs/ADR/0003-cpt-app-b2b-commerce-adr-contract-price-books.md`

> The gear **MUST** record payment terms and a credit limit per contract, readable by the payment-authorization step of order fulfillment.

- Source: `b2b-commerce/docs/ADR/0004-cpt-app-b2b-commerce-adr-contract-terms-adapter.md`

### From `crm` (requested `p1`)

> The gear **MUST** let a seller record negotiated prices for one payer as override windows bound to catalog scope keys, approved before they take effect. The resolve path **MUST** return the override in force for that payer.

- Source: `crm/docs/ADR/0002-cpt-app-crm-adr-account-price-books.md`

### From `msp-cloud-portal` (requested `p1`)

> `bss.contracts` **MUST** record, per seller and customer, price-override windows on catalog scope keys and payment terms. `bss.contracts` **MUST** publish them as versioned inputs that rating and invoicing consume.

- Source: `msp-cloud-portal/docs/ADR/0015-cpt-app-msp-cloud-portal-adr-client-group-books.md`

### From `subscription-billing` (requested `p1`)

> The gear **MUST** complete its PRD and DESIGN for term, auto-renewal and acceptance terms consumed by Subscriptions and Orders, so a contract can be bound to an order and govern renewal.

- Source: `subscription-billing/docs/ADR/0013-cpt-app-subscription-billing-adr-order-terms-instead-of-contracts.md`
