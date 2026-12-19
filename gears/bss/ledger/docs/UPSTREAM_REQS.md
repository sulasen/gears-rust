<!-- CONFLUENCE_TITLE: [BSS Ledger]: Upstream Requirements -->

# UPSTREAM_REQS — BSS Ledger

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `api-monetization` (requested `p1`)

> The gear **MUST** expose, per payer, billing account and currency, the current balance of reusable customer credit split into paid and granted portions. The gear **MUST** accept a drawdown that reduces it with an idempotency key.

- Source: `api-monetization/docs/ADR/0003-cpt-app-api-monetization-adr-prepaid-wallet-as-quota.md`

### From `api-monetization` (requested `p2`)

> `bss.ledger` **MUST** accept invoice posts from a composer that is not a Billing gear. `bss.ledger` **MUST** apply the idempotency, tax-breakdown and FX rules of its posting intake (`cpt-cf-bss-ledger-fr-invoice-post-direct-split`) to those posts. `bss.ledger` **MUST** state the minimum invoice evidence it requires from that composer.

- Source: `api-monetization/docs/ADR/0002-cpt-app-api-monetization-adr-app-invoice-composer.md`

### From `b2b-commerce` (requested `p2`)

> `bss.ledger` **MUST** publish the posting intake as a callable contract with its payload and error shapes and state that a producer other than the billing gear can post invoices and credit notes (`cpt-cf-bss-ledger-interface-posting-intake`).

- Source: `b2b-commerce/docs/ADR/0009-cpt-app-b2b-commerce-adr-app-invoice-issuer.md`

> The gear **MUST** specify the `TaxBreakdown` evidence shape in its tax input contract, so a producer outside a tax engine can supply it.

- Source: `b2b-commerce/docs/ADR/0010-cpt-app-b2b-commerce-adr-store-tax-rates.md`

> The gear **MUST** accept settlement events from a manual payment source identified by a bank reference instead of a PSP transaction id, with the same idempotency and allocation rules.

- Source: `b2b-commerce/docs/ADR/0012-cpt-app-b2b-commerce-adr-manual-remittance-settlement.md`

### From `msp-cloud-portal` (requested `p1`)

> The gear **MUST** expose a public posting intake that accepts an issued invoice document with its lines, issuer, debtor, payer and idempotency key, posts it under the S1 pattern, and returns the prior posting on replay.

- Source: `msp-cloud-portal/docs/ADR/0001-cpt-app-msp-cloud-portal-adr-app-invoice-builder.md`

### From `product-analytics` (requested `p1`)

> The billing chain **MUST** provide invoice drafting from Rating's final results with final rounding, numbering and a tax-calculation seam, and a payments seam that charges a posted invoice through a provider adapter and posts settlement and allocation idempotently per provider event; `bss.ledger` names the gears that own each.

- Source: `product-analytics/docs/ADR/0011-cpt-app-product-analytics-adr-app-billing-run.md`

### From `subscription-billing` (requested `p1`)

> The billing domain **MUST** provide an invoice and credit-note document owner that composes sealed billing groups and rated results per billing account and bill-cycle date, numbers documents gap-free per issuer, and submits them to the ledger's posting intake idempotently.

- Source: `subscription-billing/docs/ADR/0003-cpt-app-subscription-billing-adr-app-billing-documents.md`

### From `subscription-billing` (requested `p2`)

> The gear **MUST** publish the TaxBreakdown input as an SDK port with a pluggable provider, so a deployment can bind an external tax service or a rate-table provider without the caller computing tax.

- Source: `subscription-billing/docs/ADR/0005-cpt-app-subscription-billing-adr-tax-rate-table.md`
