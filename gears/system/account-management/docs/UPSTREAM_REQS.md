<!-- CONFLUENCE_TITLE: [Account Management]: Upstream Requirements -->

# UPSTREAM_REQS — Account Management

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `automation-hub` (requested `p1`)

> The gear **MUST** model a group (team or project) inside a tenant, with members and roles, such that one user can belong to several groups of the same tenant, and expose group membership for authorization decisions.

- Source: `automation-hub/docs/ADR/0001-cpt-app-automation-hub-adr-team-app-records.md`

> `account-management` **MUST** publish a tenant-deleted event that gears and apps can subscribe to.

- Source: `automation-hub/docs/ADR/0013-cpt-app-automation-hub-adr-app-deletion-saga.md`

### From `corporate-lms` (requested `p1`)

> The gear **MUST** orchestrate the deletion of a tenant's data across the gears that hold it and report completion, instead of refusing deletion while resources remain.

- Source: `corporate-lms/docs/ADR/0013-cpt-app-corporate-lms-adr-app-deletion-saga.md`

### From `corporate-lms` (requested `p2`)

> The gear **MUST** support a disabled user state that blocks authentication and revokes sessions without deleting the user, and that can be reversed.

- Source: `corporate-lms/docs/ADR/0001-cpt-app-corporate-lms-adr-bulk-roster-import.md`

> The gear **MUST** let one person hold an account in each tenant, linked across tenants by an `identity_hint` e-mail, and **MUST** record the link without merging their tenant-scoped data.

- Source: `corporate-lms/docs/ADR/0002-cpt-app-corporate-lms-adr-partner-staff-in-company-idp.md`

### From `e-signature` (requested `p2`)

> The gear **MUST** define the external-party subject type (identity by verified email within a tenant, no credentials of its own) so that other gears can attribute actions to it.

- Source: `e-signature/docs/ADR/0002-cpt-app-e-signature-adr-link-token-recipients.md`

### From `helpdesk` (requested `p2`)

> The gear **MUST** decide and document whether a person may hold memberships in several tenants. If so, it **MUST** offer a platform identity link across those memberships that preserves each tenant's isolation.

- Source: `helpdesk/docs/ADR/0008-cpt-app-helpdesk-adr-account-per-organization.md`

> The gear **MUST** ship tenant metadata schemas so that a consumer can register queryable attributes on a tenant and list tenants by them under the caller's authorization.

- Source: `helpdesk/docs/ADR/0009-cpt-app-helpdesk-adr-org-profile-resource.md`

### From `helpdesk` (requested `p3`)

> The gear **MUST** decide whether self-registration into a tenant is supported and under which tenant policy.

- Source: `helpdesk/docs/ADR/0013-cpt-app-helpdesk-adr-authenticated-only.md`

### From `hr-people` (requested `p1`)

> The gear **MUST** support a suspended user state that keeps the user's subject id, blocks new token issuance, and can be reversed, and **MUST** emit a revocation signal for the user's already-issued tokens.

- Source: `hr-people/docs/ADR/0003-cpt-app-hr-people-adr-delete-identity-on-exit.md`

### From `hr-people` (requested `p2`)

> The gear **MUST** report which children or resource associations block a tenant delete, so a caller can clear them.

- Source: `hr-people/docs/ADR/0013-cpt-app-hr-people-adr-app-retention-worker.md`

### From `msp-cloud-portal` (requested `p1`)

> The gear **MUST** run tenant deletion as a lifecycle in which registered participant gears confirm cleanup of the tenant's data before the soft delete. It **MUST** report which participant blocks it.

- Source: `msp-cloud-portal/docs/ADR/0014-cpt-app-msp-cloud-portal-adr-app-offboarding-saga.md`

### From `product-analytics` (requested `p2`)

> The gear **MUST** publish a tenant-deletion lifecycle that gears subscribe to. It **MUST** track each subscribed gear's completion of erasure or declared retention. It **MUST** report the tenant as fully erased only when all have completed.

- Source: `product-analytics/docs/ADR/0014-cpt-app-product-analytics-adr-app-deletion-saga.md`
