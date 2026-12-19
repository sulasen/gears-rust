<!-- CONFLUENCE_TITLE: [Infrastructure Resource Manager]: Upstream Requirements -->

# UPSTREAM_REQS — Infrastructure Resource Manager

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `app-hosting` (requested `p1`)

> A **`credstore` reference** is an opaque identifier a definition carries in place of a secret value. The gear **MUST** accept resource types that declare secret-bearing fields. The gear **MUST NOT** persist a secret value in a definition, a revision or an event; a secret-bearing field carries only a `credstore` reference. At apply time the adapter **MUST** resolve each `credstore` reference.

- Source: `app-hosting/docs/ADR/0003-cpt-app-app-hosting-adr-app-docker-adapter.md`

> `infrastructure-resource-manager` **MUST** guarantee that a sensitive parameter never reaches a definition, revision or event in cleartext, carrying only references (`cpt-cf-infrastructure-resource-manager-fr-secret-hygiene`).

- Source: `app-hosting/docs/ADR/0004-cpt-app-app-hosting-adr-apply-time-secret-injection.md`

### From `app-hosting` (requested `p2`)

> The platform **MUST** provide an image build from a source at a commit on its build servers. The platform **MUST** record an artifact identity (digest) that resource definitions reference. Whether this belongs to IRM or to a new build gear is the gears' decision.

- Source: `app-hosting/docs/ADR/0006-cpt-app-app-hosting-adr-app-build-runner.md`

> The gear **MUST** deliver resource and operation changes as durable, at-least-once events to subscribers within a tenant. The gear **MUST** offer an actual-state refresh of a tenant's resources.

- Source: `app-hosting/docs/ADR/0010-cpt-app-app-hosting-adr-irm-polling.md`

> The gear **MUST** authorize reads and writes per placement group (and its subtree) for a principal, beyond what `cpt-cf-infrastructure-resource-manager-fr-per-type-authz` (P2) provides, so lists and counts exclude groups the principal has no grant on.

- Source: `app-hosting/docs/ADR/0011-cpt-app-app-hosting-adr-app-team-filtering.md`

### From `developer-portal` (requested `p1`)

> The gear **MUST** register resource types that declare secret-bearing fields, keep their values outside resource state, plans and previews, and never return them.

- Source: `developer-portal/docs/ADR/0006-cpt-app-developer-portal-adr-app-platform-adapter.md`

> `infrastructure-resource-manager` **MUST** deliver `cpt-cf-infrastructure-resource-manager-fr-quota-gating` at the requested priority; that PRD requirement owns the reserve-hold-settle-fail-closed rule.

- Source: `developer-portal/docs/ADR/0007-cpt-app-developer-portal-adr-app-side-environment-caps.md`

> `infrastructure-resource-manager` **MUST** return effective tags on every resource read and listing, in addition to `cpt-cf-infrastructure-resource-manager-fr-tags`. That PRD requirement already covers key-value tags, downward inheritance and cost attribution.

- Source: `developer-portal/docs/ADR/0008-cpt-app-developer-portal-adr-group-based-cost-attribution.md`

> The gear **MUST** deliver its resource lifecycle and audit events durably to per-tenant `event-broker` topics, so a consumer can project resource state without polling.

- Source: `developer-portal/docs/ADR/0015-cpt-app-developer-portal-adr-app-deletion-saga-and-polling.md`

### From `developer-portal` (requested `p2`)

> The gear **MUST** expose its resource topology, including every relationship it holds from adapter data, through a multi-hop query or a projection that graph analytics can load; either mechanism satisfies this obligation.

- Source: `developer-portal/docs/ADR/0005-cpt-app-developer-portal-adr-tenant-wide-analytics-with-app-join.md`

> The gear **MUST** support adapters whose provider work outlasts the synchronous call bound, through an asynchronous adapter protocol that emits a progress signal during provider work and a terminal completion signal.

- Source: `developer-portal/docs/ADR/0006-cpt-app-developer-portal-adr-app-platform-adapter.md`

> `infrastructure-resource-manager` **MUST** refuse the deletion of a resource group that still holds placements, naming each blocking placement, and **MUST** delete a group only when it is empty or the caller explicitly requests a cascading delete with its placements listed.

- Source: `developer-portal/docs/ADR/0022-cpt-app-developer-portal-adr-nonempty-group-delete-guard.md`

### From `itsm-assets` (requested `p1`)

> The gear **MUST** provide discovery jobs that enumerate a provider's estate through an adapter and ingest it idempotently, hold items it cannot place in a tenant-scoped unassigned pool until they are assigned, and report whether a stored resource still matches its observed state.

- Source: `itsm-assets/docs/ADR/0001-cpt-app-itsm-assets-adr-app-discovery-pool.md`

> The gear **MUST** answer queries over its relationship model under the caller's authorization: direct relationships of a resource, multi-hop traversal in a chosen direction over chosen relationship kinds with a depth bound and a truncation flag, and filtered listing.

- Source: `itsm-assets/docs/ADR/0002-cpt-app-itsm-assets-adr-cmdb-graph-projection.md`

> The gear **MUST** support per-resource management guardrail levels (at least `no-delete` and `no-touch`) enforced inside the gear for every caller, including cascades, with a refusal that names the guardrail.

- Source: `itsm-assets/docs/ADR/0004-cpt-app-itsm-assets-adr-app-protection-flag.md`

### From `itsm-assets` (requested `p2`)

> The gear **MUST** make authorization decisions per resource type, mask payload fields the caller may not read with an explicit marker, and narrow topology results to resources the caller may see.

- Source: `itsm-assets/docs/ADR/0003-cpt-app-itsm-assets-adr-app-asset-class-authz.md`

### From `msp-cloud-portal` (requested `p1`)

> The gear **MUST** accept a caller-supplied monotonic generation precondition on an apply and refuse an apply whose generation is older than the deployment's last applied one.

- Source: `msp-cloud-portal/docs/ADR/0005-cpt-app-msp-cloud-portal-adr-app-irm-service-adapter.md`

> The gear **MUST** offer start, stop and reboot as day-2 actions for compute resource types in the first release, admitted through the same policy and quota gates as an apply.

- Source: `msp-cloud-portal/docs/ADR/0007-cpt-app-msp-cloud-portal-adr-app-virtualization-adapter.md`

> The gear **MUST** let a property carry a `credstore` reference that the adapter resolves at call time. It **MUST** treat it as a reference in previews, history and events.

- Source: `msp-cloud-portal/docs/ADR/0007-cpt-app-msp-cloud-portal-adr-app-virtualization-adapter.md`

> The gear **MUST** gate every create, resize and replace on allocation quotas through `quota-resolver` leases, holding capacity from admission until the operation is terminal and returning it on delete.

- Source: `msp-cloud-portal/docs/ADR/0008-cpt-app-msp-cloud-portal-adr-app-allocation-gate.md`

> `infrastructure-resource-manager` **MUST** publish durable, ordered state-change events per resource (created, resized, powered on or off, deleted) with their effective time. The events let a meter integrate resource-hours without polling.

- Source: `msp-cloud-portal/docs/ADR/0010-cpt-app-msp-cloud-portal-adr-app-resource-meter.md`

### From `subscription-billing` (requested `p2`)

> The gear **MUST** accept fenced commercial work orders (provision, pause, restore, stop) from `bss.entitlements` against a registered resource type in the resource tenant, and report confirmed outcomes with the effective time.

- Source: `subscription-billing/docs/ADR/0011-cpt-app-subscription-billing-adr-app-resource-adapter.md`
