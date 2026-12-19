<!-- CONFLUENCE_TITLE: [LLM Gateway]: Upstream Requirements -->

# UPSTREAM_REQS — LLM Gateway

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `ai-app-builder` (requested `p1`)

> The gear **MUST** expose a rerank operation that scores a query against a list of candidate texts with a rerank model resolved through `model-registry`. The operation **MUST** report usage in credits. It **MUST** enforce the tenant budget like every other operation.

- Source: `ai-app-builder/docs/ADR/0005-cpt-app-ai-app-builder-adr-structured-output-rerank.md`

> The gear **MUST** accept caller-supplied attribution — an app resource reference and an opaque end-user subject — and carry it into its usage records and its quota checks.

- Source: `ai-app-builder/docs/ADR/0006-cpt-app-ai-app-builder-adr-app-metering-bridge.md`

### From `automation-hub` (requested `p2`)

> The gear **MUST** accept caller-supplied attribution — the workflow id, the run id and the team id — on a request and carry it on the usage record. Other caller fields are not required.

- Source: `automation-hub/docs/ADR/0011-cpt-app-automation-hub-adr-ai-attribution-bridge.md`

### From `corporate-lms` (requested `p1`)

> The gear **MUST** accept caller-supplied attribution on each request — user, a group subject such as a department, and a resource such as a course. It **MUST** enforce quotas on those subjects and record usage with that attribution.

- Source: `corporate-lms/docs/ADR/0008-cpt-app-corporate-lms-adr-app-ai-credit-ledger.md`

### From `helpdesk` (requested `p2`)

> The gear **MUST** define a retrieval-tool contract through which a completion can call a registered retrieval service and return the source ids it used.

- Source: `helpdesk/docs/ADR/0003-cpt-app-helpdesk-adr-search-index-retrieval.md`

### From `knowledge-assistant` (requested `p1`)

> The gear **MUST** accept caller-supplied attribution subjects (for example a department) on a request. It **MUST** include them in the quota check before execution. It **MUST** carry them on the usage record after completion.

- Source: `knowledge-assistant/docs/ADR/0005-cpt-app-knowledge-assistant-adr-department-metering-bridge.md`

### From `knowledge-assistant` (requested `p2`)

> The gear **MUST** be usable as `graph-storage`'s embedding provider with tenant attribution, so embedding spend enters the same AI-credit accounting as completions.

- Source: `knowledge-assistant/docs/ADR/0008-cpt-app-knowledge-assistant-adr-embedding-cost-outside-budgets.md`
