<!-- CONFLUENCE_TITLE: [BSS Orders Workflow]: Upstream Requirements -->

# UPSTREAM_REQS — BSS Orders Workflow

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `b2b-commerce` (requested `p1`)

> The gear **MUST** allow the approval policy owner to be configured per seller tenant, so a store can bind its own policy implementation behind the approval contract instead of the deployment-wide stand-in.

- Source: `b2b-commerce/docs/ADR/0001-cpt-app-b2b-commerce-adr-buyer-approval-policy-owner.md`

> The gear **MUST** route provisioning intents per line kind to a configured fulfillment target, so that one-time physical lines go to a seller's fulfillment service through the same two-wave contract.

- Source: `b2b-commerce/docs/ADR/0002-cpt-app-b2b-commerce-adr-physical-fulfillment-receiver.md`

### From `crm` (requested `p1`)

> The approval adapter **MUST** evaluate a seller-defined policy over the order context, including line discounts against a reference book and the resolved total. It **MUST** route the request to approver levels by threshold, with escalation between levels.

- Source: `crm/docs/ADR/0003-cpt-app-crm-adr-app-discount-approval-gate.md`

> The payment gate **MUST** accept an on-account outcome for a payer with seller-granted credit terms, recorded on the order with the terms and the granting policy, as a distinct outcome from authorization and tolerate-failure.

- Source: `crm/docs/ADR/0006-cpt-app-crm-adr-on-account-terms.md`

> The gear **MUST** support an external fulfillment target per seller. An order the app hands to a seller system **MUST** carry an acknowledged hand-off and a confirmed completion, so the order can reach `completed` without Subscriptions.

- Source: `crm/docs/ADR/0007-cpt-app-crm-adr-won-at-approval-erp-handoff.md`

### From `msp-cloud-portal` (requested `p1`)

> The gear **MUST** obtain payment authorization through a published, selectable port with typed outcomes (authorized, insufficient funds, unknown) so that a deployment can answer it from prepaid balance or postpaid terms when no card gateway is used.

- Source: `msp-cloud-portal/docs/ADR/0002-cpt-app-msp-cloud-portal-adr-app-payment-ledger.md`

> The gear **MUST** let a deployment select its approval policy owner through a published contract. It **MUST** ship a built-in owner for simple seller rules (first order, order value above a threshold).

- Source: `msp-cloud-portal/docs/ADR/0012-cpt-app-msp-cloud-portal-adr-app-order-acceptance.md`

### From `subscription-billing` (requested `p1`)

> The gear **MUST** define the payment-authorization port it calls before fulfillment as a published SDK contract with typed outcomes (authorized, declined, pending, unavailable), so a deployment can bind a payments gear or a deployment-specific adapter without changing the workflow.

- Source: `subscription-billing/docs/ADR/0004-cpt-app-subscription-billing-adr-external-payment-notifications.md`
