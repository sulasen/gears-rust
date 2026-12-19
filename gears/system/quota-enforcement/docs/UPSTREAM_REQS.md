<!-- CONFLUENCE_TITLE: [Quota Enforcement]: Upstream Requirements -->

# UPSTREAM_REQS — Quota Enforcement

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `ai-app-builder` (requested `p1`)

> The gear **MUST** evaluate quotas on caller-named resource subjects in the same call as the tenant budget.

- Source: `ai-app-builder/docs/ADR/0006-cpt-app-ai-app-builder-adr-app-metering-bridge.md`

### From `app-hosting` (requested `p2`)

> The gear **MUST** hold allocation for a long-lived resource keyed by that resource, using a reservation without a one-hour ceiling or a per-resource counter axis. It **MUST** release the allocation when the resource terminates. It **MUST NOT** leave an allocation open more than one hour after its resource terminates. It **MUST** reconcile open allocations against the `infrastructure-resource-manager` resource inventory.

- Source: `app-hosting/docs/ADR/0005-cpt-app-app-hosting-adr-allocation-quotas.md`

### From `automation-hub` (requested `p1`)

> The gear **MUST** support group subjects in a hierarchy under the tenant, rate quotas at P1, and a resolution plan that charges every applicable quota (an AND across group and tenant) in one evaluation.

- Source: `automation-hub/docs/ADR/0005-cpt-app-automation-hub-adr-team-budget-bridge.md`

### From `developer-portal` (requested `p1`)

> `system.quota-enforcement` **MUST** hold AI-credit quotas for subjects below the tenant that an app names, such as a team group. `llm-gateway` **MUST** pass the app-named team subject to `system.quota-enforcement` in its pre-flight check. A team cap is then enforced before the provider call.

- Source: `developer-portal/docs/ADR/0014-cpt-app-developer-portal-adr-app-side-ai-caps.md`

### From `e-signature` (requested `p2`)

> The gear **MUST** deliver rate quotas (`cpt-cf-quota-enforcement-fr-quota-type-rate-declared`) that can be declared once as a template for a subject type and applied to any subject key on first use, so that ephemeral keys such as client addresses need no quota created in advance.

- Source: `e-signature/docs/ADR/0012-cpt-app-e-signature-adr-cluster-cache-throttling.md`

### From `itsm-assets` (requested `p2`)

> The gear **MUST** let any deployment that runs `llm-gateway` enforce an AI-credit cap per tenant whose period is configured per tenant (the app's period is one month), rejecting a request before the provider call.

- Source: `itsm-assets/docs/ADR/0015-cpt-app-itsm-assets-adr-app-ai-credit-meter.md`

### From `knowledge-assistant` (requested `p1`)

> The gear **MUST** derive subjects from the `resource-group` hierarchy (the user's department and its ancestors) at evaluation time, so a caller charges a department rollup without naming each ancestor.

- Source: `knowledge-assistant/docs/ADR/0005-cpt-app-knowledge-assistant-adr-department-metering-bridge.md`

### From `msp-cloud-portal` (requested `p1`)

> The gear **MUST** apply a complete set of quotas keyed by an external source and revision in one transaction, replacing the source's previous set and returning the prior result on replay; this set-scoped apply is distinct from `cpt-cf-quota-enforcement-fr-bulk-quota-crud` (P2).

- Source: `msp-cloud-portal/docs/ADR/0006-cpt-app-msp-cloud-portal-adr-app-quota-adapter.md`

> The gear **MUST** evaluate, for a charge in a tenant, the quotas of that tenant's ancestors that opt in for the metric. It **MUST** admit the charge only if every one of them admits it, atomically.

- Source: `msp-cloud-portal/docs/ADR/0009-cpt-app-msp-cloud-portal-adr-reseller-pool-dual-charge.md`

### From `product-analytics` (requested `p2`)

> `quota-enforcement` **MUST** support a recurring consumption period anchored at a caller-supplied instant (monthly or yearly from that anchor, in UTC), resetting the counter at each anchored boundary with the same attribution rules as calendar periods (`cpt-cf-quota-enforcement-fr-period-semantics`).

- Source: `product-analytics/docs/ADR/0004-cpt-app-product-analytics-adr-billing-period-quotas.md`

> The gear **MUST** offer a clamping enforcement mode in which a debit is admitted up to the remaining capacity and the decision returns the admitted amount, idempotently under the request's key.

- Source: `product-analytics/docs/ADR/0005-cpt-app-product-analytics-adr-partial-batch-acceptance.md`
