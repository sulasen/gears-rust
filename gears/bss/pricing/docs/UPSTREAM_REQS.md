<!-- CONFLUENCE_TITLE: [BSS Pricing]: Upstream Requirements -->

# UPSTREAM_REQS — BSS Pricing

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `api-monetization` (requested `p3`)

> The gear **MUST** record on each book a flag that states whether its prices may derive from a named source book, together with the rate and rounding rule used. The gear **MUST** submit that flag to the same approval flow that a price change uses.

- Source: `api-monetization/docs/ADR/0006-cpt-app-api-monetization-adr-price-book-per-currency.md`

### From `b2b-commerce` (requested `p1`)

> The gear **MUST** resolve a price for a buyer tenant by precedence of customer-specific books (from a contract or a customer group) over the list book of the same currency, per SKU and date, returning the price id and the book it came from, without requiring a plan per customer.

- Source: `b2b-commerce/docs/ADR/0003-cpt-app-b2b-commerce-adr-contract-price-books.md`

### From `b2b-commerce` (requested `p2`)

> The gear **MUST** accept a batch of draft prices for one book keyed by SKU in one call. It **MUST** return per-item outcomes. It **MUST** submit them as one approval unit.

- Source: `b2b-commerce/docs/ADR/0005-cpt-app-b2b-commerce-adr-app-catalog-import.md`

> The gear **MUST** support volume and graduated price models on one-time entries, keyed by the quantity of the order item, and return the applicable band in resolve.

- Source: `b2b-commerce/docs/ADR/0008-cpt-app-b2b-commerce-adr-pack-skus-for-quantity-breaks.md`

### From `crm` (requested `p1`)

> The gear **MUST** return, for a plan revision, a date and a set of item quantities (and optional pins), the per-line and total amounts with the price model applied — tiers, minimum fees and active promotions — as a nonbinding preview distinct from the resolve contract.

- Source: `crm/docs/ADR/0001-cpt-app-crm-adr-app-quote-preview.md`

> The gear **MUST** apply a mapping from a customer or customer group to a book, so that a later standard-book price change reaches that book without re-entry.

- Source: `crm/docs/ADR/0002-cpt-app-crm-adr-account-price-books.md`

### From `subscription-billing` (requested `p2`)

> The gear **MUST** let one plan revision bind entries in several currency books, and resolve the binding by the buyer's billing currency, so one plan serves every currency the seller prices it in.

- Source: `subscription-billing/docs/ADR/0007-cpt-app-subscription-billing-adr-plan-family-per-currency.md`
