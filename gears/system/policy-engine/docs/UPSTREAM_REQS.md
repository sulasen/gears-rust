<!-- CONFLUENCE_TITLE: [Policy Engine]: Upstream Requirements -->

# UPSTREAM_REQS — Policy Engine

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `app-hosting` (requested `p2`)

> The gear **MUST** support obligations on admission. The gear **MUST** support request modification on admission: clamp a value, add a label, require a field. The gear **MUST** return an approval outcome to the caller together with the document that produced it.

- Source: `app-hosting/docs/ADR/0012-cpt-app-app-hosting-adr-app-guardrails.md`

### From `automation-hub` (requested `p2`)

> The gear **MUST** return permit obligations with an admit decision; the obligation `requires approval` is in scope. The gear **MUST** keep a decision record retrievable by the request's correlation id.

- Source: `automation-hub/docs/ADR/0009-cpt-app-automation-hub-adr-in-process-deploy-gate.md`

> The gear **MUST** decide whether a non-tenant target (a group inside a tenant) can be an assignment target with its own authoring rights and barrier, and support it if so.

- Source: `automation-hub/docs/ADR/0010-cpt-app-automation-hub-adr-team-property-policy.md`

### From `developer-portal` (requested `p1`)

> The gear **MUST** support an outcome that requires approval. The outcome has three parts: (a) a rule names an obligation; (b) the admission result returns the obligation; (c) the gate admits a later request that carries evidence satisfying the obligation. The requesting app **MUST NOT** sign that evidence itself.

- Source: `developer-portal/docs/ADR/0009-cpt-app-developer-portal-adr-app-approval-ledger.md`

### From `itsm-assets` (requested `p2`)

> The gear **MUST** be able to return obligations with an admission (such as "requires approval") and keep a decision log, in addition to denials.

- Source: `itsm-assets/docs/ADR/0006-cpt-app-itsm-assets-adr-app-approval-workflow.md`
