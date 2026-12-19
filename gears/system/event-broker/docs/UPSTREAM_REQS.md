<!-- CONFLUENCE_TITLE: [Event Broker]: Upstream Requirements -->

# UPSTREAM_REQS — Event Broker

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `ai-app-builder` (requested `p1`)

> The gear **MUST** define a deletion saga contract with four parts: (a) the gear publishes a lifecycle event for a tenant or resource; (b) each subscribed gear acknowledges after deleting its data; (c) the gear redelivers the event until acknowledged; (d) the gear exposes a queryable completion state.

- Source: `ai-app-builder/docs/ADR/0014-cpt-app-ai-app-builder-adr-app-deletion-saga.md`

### From `api-monetization` (requested `p2`)

> The gear **MUST** deliver events of a topic to a registered external HTTPS endpoint, where each delivery is (a) signed with a per-endpoint secret; (b) at least once with a stable event id; (c) bounded in retries; (d) isolated per tenant.

- Source: `api-monetization/docs/ADR/0012-cpt-app-api-monetization-adr-webhook-dispatcher.md`

### From `app-hosting` (requested `p1`)

> The gear **MUST** deliver a topic's events to a registered external HTTP endpoint (outbound push), and **MUST** support named consumer groups instead of answering `501`.

- Source: `app-hosting/docs/ADR/0002-cpt-app-app-hosting-adr-app-webhook-receiver.md`

### From `app-hosting` (requested `p2`)

> The gear **MUST** provide outbound push delivery of a topic's events to a registered endpoint with retry and backoff, deduplication by event id, and a consumer-facing dead-letter topic.

- Source: `app-hosting/docs/ADR/0013-cpt-app-app-hosting-adr-app-notification-dispatcher.md`

> The platform **MUST** cascade the deletion of a tenant or of a `resource-group` entity to every gear that holds resources tied to it. The platform **MUST** track acknowledgement per gear. The platform **MUST** report completion. The owner — `event-broker` as the carrier, `resource-group` as the owner of the entity, or a new lifecycle gear — is the gears' decision.

- Source: `app-hosting/docs/ADR/0014-cpt-app-app-hosting-adr-app-deletion-saga.md`

### From `automation-hub` (requested `p1`)

> A platform lifecycle contract **MUST** let the deletion of a tenant or an app-owned scope fan out to every gear that holds its data. It **MUST** report completion when every gear acknowledges.

- Source: `automation-hub/docs/ADR/0013-cpt-app-automation-hub-adr-app-deletion-saga.md`

### From `corporate-lms` (requested `p2`)

> The gear **MUST** support push delivery of a topic's events to a registered webhook or notification channel, with retries.

- Source: `corporate-lms/docs/ADR/0011-cpt-app-corporate-lms-adr-app-mail-notifications.md`

> The gear **MUST** carry lifecycle events that let every gear holding a subject's or tenant's data delete it and acknowledge the deletion.

- Source: `corporate-lms/docs/ADR/0013-cpt-app-corporate-lms-adr-app-deletion-saga.md`

### From `crm` (requested `p1`)

> The gear **MUST** offer push subscriptions to external HTTPS endpoints per tenant. It **MUST** sign the body from a tenant secret. It **MUST** deliver at least once, carrying the event id that lets the consumer deliver once per endpoint. It **MUST** retry with backoff for 24 hours. It **MUST** expose a dead-letter view that the tenant admin can inspect and retry.

- Source: `crm/docs/ADR/0013-cpt-app-crm-adr-app-webhook-dispatcher.md`

### From `developer-portal` (requested `p1`)

> The platform **MUST** cascade the deletion of a tenant or of a `resource-group` entity to every gear that holds resources tied to it. The platform **MUST** track acknowledgement per gear. The platform **MUST** report completion. `event-broker` **MUST** carry the saga and expose per-gear acknowledgement.

- Source: `developer-portal/docs/ADR/0015-cpt-app-developer-portal-adr-app-deletion-saga-and-polling.md`

### From `e-signature` (requested `p2`)

> The gear **MUST** support push subscriptions to external HTTPS endpoints. Per subscription the gear **MUST** provide an endpoint, an event-type filter, a signing-secret reference in `credstore`, a retry schedule, a dead-letter list with redelivery and per-endpoint isolation. All egress **MUST** go through `oagw`.

- Source: `e-signature/docs/ADR/0009-cpt-app-e-signature-adr-app-webhook-dispatcher.md`

### From `hr-people` (requested `p2`)

> The gear **MUST** support a tenant-scoped deletion saga in which each participating gear confirms removal of its data before completion is published.

- Source: `hr-people/docs/ADR/0013-cpt-app-hr-people-adr-app-retention-worker.md`

### From `hr-people` (requested `p3`)

> The gear **MUST** support push delivery of events to a registered HTTPS endpoint, with retries.

- Source: `hr-people/docs/ADR/0011-cpt-app-hr-people-adr-app-notification-worker.md`

### From `itsm-assets` (requested `p1`)

> The platform **MUST** provide, through `event-broker`, a cross-gear deletion cascade for a tenant or a subject in which every gear holding its data acknowledges deletion and completion is reported only after every acknowledgement.

- Source: `itsm-assets/docs/ADR/0013-cpt-app-itsm-assets-adr-app-deletion-saga.md`

### From `knowledge-assistant` (requested `p1`)

> The platform **MUST** cascade the deletion of a tenant or of a `resource-group` entity to every gear that holds resources tied to it. The platform **MUST** track acknowledgement per gear. The platform **MUST** report completion. The owner — `event-broker` as the carrier, `resource-group` as the owner of the entity, or a new lifecycle gear — is the gears' decision.

- Source: `knowledge-assistant/docs/ADR/0009-cpt-app-knowledge-assistant-adr-app-deletion-saga.md`

### From `product-analytics` (requested `p2`)

> The gear **MUST** carry events up to 1 MiB through a referenced-payload mechanism that is transparent to producers and consumers, with the same ordering and deduplication guarantees as inline events.

- Source: `product-analytics/docs/ADR/0013-cpt-app-product-analytics-adr-oversize-event-rejection.md`
