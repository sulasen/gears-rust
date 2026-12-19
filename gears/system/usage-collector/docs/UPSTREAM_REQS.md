<!-- CONFLUENCE_TITLE: [Usage Collector]: Upstream Requirements -->

# UPSTREAM_REQS — Usage Collector

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `ai-app-builder` (requested `p1`)

> The gear **MUST** aggregate usage over a tenant subtree in one query.

- Source: `ai-app-builder/docs/ADR/0006-cpt-app-ai-app-builder-adr-app-metering-bridge.md`

### From `app-hosting` (requested `p2`)

> The gear **MUST** accept a time bucket (day, month) as a grouping dimension in aggregated usage queries.

- Source: `app-hosting/docs/ADR/0015-cpt-app-app-hosting-adr-app-folded-series.md`

### From `automation-hub` (requested `p1`)

> The gear **MUST** offer a log record type that stores per-step execution records with status, timing, attempt and an optional payload reference. Each record **MUST** (a) be isolated per tenant; (b) be subject to the retention setting; (c) be redacted; (d) be queryable by run id.

- Source: `automation-hub/docs/ADR/0008-cpt-app-automation-hub-adr-app-run-log-store.md`

### From `corporate-lms` (requested `p1`)

> The gear **MUST** let an app query aggregated usage of its own tenant grouped by the attribution dimensions recorded on the usage.

- Source: `corporate-lms/docs/ADR/0008-cpt-app-corporate-lms-adr-app-ai-credit-ledger.md`

### From `developer-portal` (requested `p1`)

> The gear **MUST** accept a time bucket (hour, day, month) as a grouping dimension of an aggregated query and return one value per bucket and group in one call.

- Source: `developer-portal/docs/ADR/0011-cpt-app-developer-portal-adr-app-folded-daily-series.md`

### From `developer-portal` (requested `p2`)

> The gear **MUST** hand its records, with declared metadata and period, to a rating consumer so that a rated amount can be reproduced for any past period.

- Source: `developer-portal/docs/ADR/0010-cpt-app-developer-portal-adr-app-rate-card.md`

### From `itsm-assets` (requested `p2`)

> The gear **MUST** aggregate the credits `llm-gateway` reports per tenant and per configured period for any deployment that runs the gateway.

- Source: `itsm-assets/docs/ADR/0015-cpt-app-itsm-assets-adr-app-ai-credit-meter.md`

### From `product-analytics` (requested `p2`)

> The gear, or an event-analytics gear it names, **MUST** store tenant-isolated events with open property schemas and subject identity merges, answer time-bucketed counts with breakdowns and ordered per-subject sequence queries, and erase a subject's events on request.

- Source: `product-analytics/docs/ADR/0002-cpt-app-product-analytics-adr-app-event-store.md`
