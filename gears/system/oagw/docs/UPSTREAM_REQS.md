<!-- CONFLUENCE_TITLE: [OAGW]: Upstream Requirements -->

# UPSTREAM_REQS — OAGW

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `automation-hub` (requested `p1`)

> The gear **MUST** offer an inbound mode that terminates public HTTP requests on registered paths. It **MUST** authenticate each request by a per-route declared scheme (none, basic, header, JWT) and IP allowlist, and enforce a body limit. It **MUST** hand the request to a registered consumer together with the tenant stored on the route; the tenant is never taken from the caller.

- Source: `automation-hub/docs/ADR/0003-cpt-app-automation-hub-adr-app-trigger-gateway.md`

### From `automation-hub` (requested `p2`)

> The gear **MUST** declare its request and response body limits. It **MUST** support streaming bodies above 16 MiB.

- Source: `automation-hub/docs/ADR/0015-cpt-app-automation-hub-adr-app-size-caps.md`

### From `corporate-lms` (requested `p1`)

> The gear **MUST** offer credentialed mail egress that an app can use without holding the relay's secret.

- Source: `corporate-lms/docs/ADR/0011-cpt-app-corporate-lms-adr-app-mail-notifications.md`

### From `crm` (requested `p1`)

> The gear **MUST** support delegated OAuth 2.0 per end user: store a refresh token reference per user and upstream. It **MUST** renew access tokens before expiry. It **MUST** inject the user's token on calls made by an authorized service on that user's behalf.

- Source: `crm/docs/ADR/0009-cpt-app-crm-adr-app-mailbox-token-refresh.md`

### From `helpdesk` (requested `p1`)

> The gear **MUST** offer inbound mail ingestion (or a chartered `email-gateway` gear **MUST**), polling or receiving mail for a tenant-scoped mailbox with a `credstore` credential. It **MUST** thread messages by `Message-ID`/`In-Reply-To`. It **MUST** deduplicate by `Message-ID`. It **MUST** report bounces. It **MUST** deliver a normalised envelope to a consumer.

- Source: `helpdesk/docs/ADR/0001-cpt-app-helpdesk-adr-app-mail-channel.md`

### From `helpdesk` (requested `p2`)

> When an inbound-mail owner exists (an inbound `oagw` mode or an `email-gateway` gear), it **MUST** parse MIME messages into normalised bodies and attachments; until then the app's mail worker parses MIME (ADR-0001).

- Source: `helpdesk/docs/ADR/0012-cpt-app-helpdesk-adr-no-ocr.md`

### From `hr-people` (requested `p2`)

> The gear **MUST** support OAuth 2.0 authorization-code upstream credentials with refresh, in which a person completes consent once and `oagw` refreshes the token thereafter.

- Source: `hr-people/docs/ADR/0009-cpt-app-hr-people-adr-vendor-drift-report-only.md`

> The gear, or a notification gear, **MUST** offer an outbound message contract with templates, per-recipient deduplication, retry with backoff and delivery status records.

- Source: `hr-people/docs/ADR/0011-cpt-app-hr-people-adr-app-notification-worker.md`
