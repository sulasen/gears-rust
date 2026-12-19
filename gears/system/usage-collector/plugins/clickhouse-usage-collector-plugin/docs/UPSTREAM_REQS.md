<!-- CONFLUENCE_TITLE: [ClickHouse Usage Collector Plugin]: Upstream Requirements -->

# UPSTREAM_REQS — ClickHouse Usage Collector Plugin

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `api-monetization` (requested `p1`)

> `usage-collector.clickhouse-usage-collector-plugin` **MUST** implement the core's invalidation model (`cpt-cf-usage-collector-fr-record-invalidation`): an accepted invalidation entry and the record it withdraws contribute nothing to any aggregation or rollup, while a raw read or feed returns the withdrawn record marked withdrawn with its reason, with the plugin's stated consistency bound.

- Source: `api-monetization/docs/ADR/0013-cpt-app-api-monetization-adr-correction-reconciliation.md`
