# PRD

## 1. Overview

**Purpose**: Simple User Settings provides basic user preferences storage and retrieval. It allows users to persist key-value configuration data at the user level.

**Target Users**:
- **Platform Developers** — store user preferences for applications
- **External API Consumers** — manage user settings via REST API

**Key Problems Solved**:
- **Settings persistence**: reliable storage for user preferences
- **Tenant isolation**: user settings scoped to tenant context
- **Simple API**: easy-to-use key-value interface

**Success Criteria**:
- Settings operations < 100ms P99
- Data consistency and durability

**Capabilities**:
- Store user settings as key-value pairs
- Retrieve user settings by key
- Update existing settings
- Delete user settings

## 2. Actors

### 2.1 Human Actors

#### End User

**ID**: `cpt-cf-simple-user-settings-actor-end-user`

<!-- cpt-cf-id-content -->
**Role**: Platform user who stores and retrieves personal preferences and configuration data.
<!-- cpt-cf-id-content -->

### 2.2 System Actors

#### Consumer Application

**ID**: `cpt-cf-simple-user-settings-actor-consumer`

<!-- cpt-cf-id-content -->
**Role**: Application gear that stores/retrieves user settings on behalf of end users.
<!-- cpt-cf-id-content -->

## 3. Use Cases

### Store User Settings

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-usecase-store`

<!-- cpt-cf-id-content -->
User stores preference data (JSON format) associated with their account. System saves settings scoped to user and tenant.

**Actors**: `cpt-cf-simple-user-settings-actor-end-user`, `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Retrieve User Settings

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-usecase-retrieve`

<!-- cpt-cf-id-content -->
User or application retrieves stored settings by key or all settings. System returns data scoped to user and tenant.

**Actors**: `cpt-cf-simple-user-settings-actor-end-user`, `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Update User Settings

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-usecase-update`

<!-- cpt-cf-id-content -->
User or application modifies existing settings. System merges updates with existing data.

**Actors**: `cpt-cf-simple-user-settings-actor-end-user`, `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

## 4. Functional Requirements

### Settings Storage

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-storage`

<!-- cpt-cf-id-content -->
System SHALL store settings as JSON key-value pairs, support nested JSON objects, with tenant-scoped storage.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Settings Retrieval

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-retrieval`

<!-- cpt-cf-id-content -->
System SHALL retrieve all settings for a user and retrieve a specific setting by key. For the fixed fields (`theme`, `language`), missing values are returned as defaults (`null`). For named settings, which have no defined default, a key that is not set is reported as not found (404), and it is simply absent from the list of all named settings.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Settings Management

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-management`

<!-- cpt-cf-id-content -->
System SHALL support updating existing settings, deleting settings by key, and merging updates with existing settings.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Fixed-Field Access

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-fixed-fields`

<!-- cpt-cf-id-content -->
For the fixed fields, the gear SHALL expose `GET`, `POST` and `PATCH` on `/simple-user-settings/v1/settings`.

- `GET` SHALL return the caller's `user_id`, `tenant_id`, `theme` and `language`. A field that has never been set SHALL be returned as `null`. A read SHALL NOT create or change a row.
- `POST` SHALL replace both fields: `theme` and `language` SHALL both be present as strings, and the result SHALL be stored as the caller's complete fixed-field record. The response SHALL be `200` with the stored values. An empty string is a valid value and is distinct from `null`.
- `PATCH` SHALL update only the fields present as strings in the request body; an omitted field, or a field whose value is `null`, SHALL leave the stored value unchanged. `PATCH` SHALL create the record if it does not exist. An empty object SHALL be accepted and SHALL change nothing. The response SHALL be `200` with the resulting record.
- A request body that is not valid JSON SHALL be rejected with `400`; a `POST` body missing a required field SHALL be rejected with `422`. A `theme` or `language` longer than `max_field_length` (default 100 bytes) SHALL be rejected with `400` and a field violation on that field.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Named Setting List

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-named-list`

<!-- cpt-cf-id-content -->
`GET /simple-user-settings/v1/named-settings` SHALL return every named setting of the caller in the caller's tenant as `{"settings": [{"key": "...", "value": <json>}, ...]}`, ordered by key ascending. The list SHALL be empty when the caller has none. The response SHALL be unpaged and SHALL NOT include settings of another user or another tenant.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Named Setting Read

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-named-read`

<!-- cpt-cf-id-content -->
`GET /simple-user-settings/v1/named-settings/{key}` SHALL return `{"key": "...", "value": <json>}` for a key the caller has set. It SHALL return `404` when the key is not set. A key that violates the key syntax in `cpt-cf-simple-user-settings-fr-validation` SHALL be rejected with `400` and a field violation on `key`. A stored JSON `null` SHALL be returned as the value, not treated as absence.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Named Setting Write

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-named-write`

<!-- cpt-cf-id-content -->
`PUT /simple-user-settings/v1/named-settings/{key}` SHALL create the key or replace its value. The body SHALL be `{"value": <any JSON value>}`, including `null`. The response SHALL be `200` with `{"key": "...", "value": <stored value>}` both when the key was created and when it was replaced; the gear SHALL NOT use `201`. The operation SHALL be an idempotent upsert on `(tenant_id, user_id, key)`: repeating the same request SHALL leave the same value and answer `200`. A key or value outside the bounds in `cpt-cf-simple-user-settings-fr-validation` SHALL be rejected with `400`, a request body over the named-route limit SHALL be rejected with `413`, and a new key over the count bound in `cpt-cf-simple-user-settings-fr-limits` SHALL be rejected with `429`.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Named Setting Delete

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-named-delete`

<!-- cpt-cf-id-content -->
`DELETE /simple-user-settings/v1/named-settings/{key}` SHALL remove the key and answer `204` whether or not the key was set. The deletion SHALL be permanent: a later `GET` of that key SHALL answer `404` and the key SHALL be absent from the list. A malformed key SHALL be rejected with `400`.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Named Settings Erasure

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-named-delete-all`

<!-- cpt-cf-id-content -->
`DELETE /simple-user-settings/v1/named-settings` SHALL remove every named setting of the caller in the caller's tenant in one call and answer `204`, whether or not any were set. It SHALL NOT remove another user's settings, another tenant's settings, or the caller's fixed `theme`/`language` record. This is the erasure path for a user leaving (for example, `ka-061`).

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Ownership and Scoping

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-scoping`

<!-- cpt-cf-id-content -->
Every operation SHALL be scoped to the authenticated caller's `user_id` and `tenant_id`, both taken from the security context. A `user_id` or `tenant_id` supplied in the request body or path SHALL NOT select a different record. A caller SHALL NOT read, list, write or delete another user's settings, including a user in the same tenant, and SHALL NOT read or write settings in another tenant. A request outside the caller's authorization scope SHALL be answered `404`, not `403`, so the gear does not disclose that the record exists. The same user in two tenants SHALL have two independent sets of settings.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Defaults and Fallback

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-defaults`

<!-- cpt-cf-id-content -->
The gear SHALL report absence rather than invent a value. For the fixed fields, an unset `theme` or `language` SHALL be `null`. For a named setting, an unset key SHALL be `404` on a direct read and absent from the list. The gear SHALL NOT read tenant-level settings or apply a product default for a user: resolving an effective value is the consumer's job. Deleting a named key SHALL make it unset, so a consumer that falls back to its tenant default (for example, `ka-055`) or to a documented default (for example, `hd-032`) sees the absence and applies that default. A stored JSON `null` is a value and SHALL be returned as such; it SHALL NOT be reported as `404`.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Validation

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-validation`

<!-- cpt-cf-id-content -->
The gear SHALL validate inputs before storing them and SHALL return a canonical error with a field violation naming the offending field. The bounds are:

- Fixed `theme` and `language`: at most `max_field_length` bytes (default 100).
- Named key: 1–128 characters from `A–Z a–z 0–9 . _ - :`.
- Named value: at most `named_value_max_bytes` bytes after serialization to JSON (default 4096). The bound applies to the stored value, not to the request body.
- JSON nesting: a value nested deeper than 128 levels SHALL be rejected while the body is parsed.
- Named-route request body: at most 4 × `named_value_max_bytes` + 1 KiB; a larger body SHALL be rejected with `413` before it is parsed.

A malformed key, an oversized fixed field or an oversized value SHALL be `400`; an oversized body SHALL be `413`. The error SHALL name `key`, `value`, `theme` or `language` in `context.field_violations[].field`.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Limits

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-limits`

<!-- cpt-cf-id-content -->
The gear SHALL enforce `named_settings_per_user` (default 256, maximum 4096) per user and tenant. A `PUT` that would create a new key when the caller already holds the bound SHALL be rejected with `429` and a canonical `resource_exhausted` error carrying a quota violation with subject `NAMED_SETTINGS_PER_USER`; the request is valid once the caller deletes a key. Replacing the value of an existing key at the bound SHALL still succeed. Deleting a key SHALL free one slot. The gear SHALL validate its configuration at startup: `named_settings_per_user` SHALL be 1–4096, `named_value_max_bytes` SHALL be 1–65535, and their product SHALL be at most 16 MiB; a configuration outside these bounds SHALL stop the gear from starting.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Concurrency

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-concurrency`

<!-- cpt-cf-id-content -->
`PUT` and `DELETE` SHALL be safe to retry: `PUT` is an upsert on `(tenant_id, user_id, key)` and `DELETE` is idempotent. Whether a key is new, the caller's key count and the write SHALL be evaluated in one `SERIALIZABLE` transaction, and a transaction that loses a serialization conflict SHALL be retried. A new key over the count bound SHALL be refused before anything is written, so there is no compensating delete. Two concurrent `PUT`s that would both create a new key at the bound SHALL result in exactly one stored key; the other request SHALL be refused with `429`, or with `500` if the retry budget is exhausted. If contention outlasts the retries, the request SHALL fail with `500` and SHALL be safe to repeat. No request SHALL leave a partial write.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

### Error Shapes

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-fr-error-shapes`

<!-- cpt-cf-id-content -->
The gear SHALL answer with the platform's canonical problem shape (`type`, `title`, `status`, `detail`, `context`) and the following statuses:

| Condition | Status |
|---|---|
| Missing or invalid authentication | `401` |
| A named key is not set | `404` |
| A request is outside the caller's scope, including another user's or another tenant's settings | `404` (masked; never `403` for an existing record) |
| Malformed key, oversized fixed field or oversized value, or invalid JSON | `400` |
| A required fixed field is missing | `422` |
| A named-route body over the size limit | `413` |
| A new named key over the per-user count bound | `429` |
| A database or internal failure, including exhausted serialization retries | `500` |

The settings-resource errors (validation, not-found and quota) SHALL carry `context.resource_type` = `cf.simple_user_settings.settings.user.v1~`; validation errors SHALL also carry a `context.field_violations` entry. The `429` SHALL carry `context.violations[]` with subject `NAMED_SETTINGS_PER_USER`. A `500` SHALL NOT expose internal diagnostics in `detail`.

**Actors**: `cpt-cf-simple-user-settings-actor-consumer`
<!-- cpt-cf-id-content -->

## 5. Non-Functional Requirements

### Response Time

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-nfr-response-time`

<!-- cpt-cf-id-content -->
System SHALL respond in < 100ms P99 for reads and < 200ms P99 for writes.
<!-- cpt-cf-id-content -->

### Tenant Isolation

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-nfr-tenant-isolation`

<!-- cpt-cf-id-content -->
System SHALL ensure settings are strictly scoped to the caller's tenant and user. Within a tenant, only the owning user SHALL read or write that user's settings; a request for another user's settings SHALL be answered `404`, and a request in another tenant SHALL be answered `404`. User authentication is required; anonymous access is refused.
<!-- cpt-cf-id-content -->

### Data Consistency

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-nfr-consistency`

<!-- cpt-cf-id-content -->
System SHALL provide ACID guarantees for writes with no partial updates. A write that returns success SHALL be committed; a failed write SHALL leave no partial change.
<!-- cpt-cf-id-content -->

### Durability

**ID**: [ ] `p1` `cpt-cf-simple-user-settings-nfr-durability`

<!-- cpt-cf-id-content -->
System SHALL persist every acknowledged write. Once a write returns `200` or `204`, a subsequent read SHALL observe the new value; the gear SHALL NOT hold authoritative setting state in process memory. A delete SHALL be permanent: no tombstone, history or undo copy is retained.
<!-- cpt-cf-id-content -->

## 6. Current Implementation Coverage

`DESIGN.md` describes the current implementation. Every functional requirement in §4 is covered by the current implementation as described there. The following capabilities are not covered by the current implementation; they are deliberately not requirements of this PRD, and a consumer that needs them must supply them itself.

### 6.1 Not Provided

| Capability | What the gear does instead | Consequence for consumers |
|---|---|---|
| Tenant-level defaults or inheritance for user settings | Stores only the caller's own `(tenant_id, user_id)` values. An unset fixed field is `null`; an unset named key is `404` and absent from the list. | The consumer resolves the effective value, for example from `settings-service` or its own defaults. This is the fallback that `ka-055` ("deleting a preference restores the tenant default") and `hd-032` ("missing preferences return documented defaults") rely on. |
| Delete or reset of the fixed `theme`/`language` record | There is no `DELETE /settings`; `PATCH` with `null` leaves the field unchanged, and `POST` requires both fields as strings. | A consumer that must erase fixed fields overwrites them (for example with empty strings) or stores erasable preferences as named settings. `ka-061` erasure therefore uses `DELETE /named-settings`. |
| Pagination, filtering or search of named settings | `GET /named-settings` returns every key in one response, ordered by key. | The configured count and value bounds keep one response within 16 MiB. |
| Schema validation of named values | Values are free-form JSON; only size and nesting depth are enforced. | The consumer validates the shape of its own preferences. |
| History, versioning or undo | A replaced value is not retained; a delete is permanent. | The consumer keeps its own history if it needs one. |
| Cross-user or administrative reads | A caller can read and write only its own settings in its own tenant; another user's key is `404` and absent from the list. | An administrator cannot inspect a user's settings through this gear. |
| Bulk create or update | Writes are one key per request; only `DELETE /named-settings` is bulk. | The consumer issues one request per key. |
| A gear-imposed query deadline | The gear relies on the database. `statement_timeout` and `transaction_timeout` have no default. | A deployment that needs a deadline on a stalled query must set them; a failure surfaces as `500`. |
| Named settings across a rollback | Migration `002`'s `down()` drops `named_settings` and deletes every stored named setting. During a rolling upgrade, a node without `002` has no `/named-settings` routes. | A downgrade that must keep the data leaves the table in place; a client treats `404` on `/named-settings` from an old node as "not available yet". |

### 6.2 Consumer Bindings

| App requirement | What it needs from this gear | Gear requirements |
|---|---|---|
| `ka-055` — user preferences | Store, read, list and delete per-user preferences; another user is unaffected; a deleted key becomes unset so the app can apply the tenant default. | `cpt-cf-simple-user-settings-fr-named-write`, `cpt-cf-simple-user-settings-fr-named-read`, `cpt-cf-simple-user-settings-fr-named-list`, `cpt-cf-simple-user-settings-fr-named-delete`, `cpt-cf-simple-user-settings-fr-scoping`, `cpt-cf-simple-user-settings-fr-defaults` |
| `ka-061` — user erasure | Remove every named setting of the user in one call. | `cpt-cf-simple-user-settings-fr-named-delete-all`, `cpt-cf-simple-user-settings-fr-scoping` |
| `hd-032` — per-agent preferences | Store, read and list per-agent preferences; another user cannot read them; a missing key is observable so the app can return its documented default. | `cpt-cf-simple-user-settings-fr-named-write`, `cpt-cf-simple-user-settings-fr-named-read`, `cpt-cf-simple-user-settings-fr-named-list`, `cpt-cf-simple-user-settings-fr-scoping`, `cpt-cf-simple-user-settings-fr-defaults` |

## 7. Out of Scope

- Settings versioning/history
- Settings sharing between users
- Complex query capabilities
- Settings validation schemas

## Appendix

### Change Log

| Date | Version | Author | Changes |
|------|---------|--------|---------|
| 2026-02-09 | 0.1.0 | System | Initial PRD for cypilot validation |
| 2026-12-16 | 0.1.1 | factory | Re-key IDs `fdd-user-settings-*` → `cpt-cf-simple-user-settings-*` (actors, use cases, FR/NFR); drop `-v1` suffixes; `fdd-id-content` markers → `cpt-cf-id-content` |
| 2026-12-18 | 0.2.0 | owner | Finish the PRD: add endpoint-level FRs (fixed fields, named settings list/read/write/delete/delete-all, scoping, defaults, validation, limits, concurrency, error shapes), a durability NFR, and an implementation-coverage/consumer-binding section. Keep `fr-storage`, `fr-retrieval`, `fr-management`, `nfr-response-time`, `nfr-tenant-isolation`, `nfr-consistency`. |
