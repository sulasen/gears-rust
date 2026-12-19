<!-- CONFLUENCE_TITLE: [Chat Engine]: Upstream Requirements -->

# UPSTREAM_REQS — Chat Engine

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `ai-app-builder` (requested `p1`)

> The gear **MUST** support an external participant: (a) the session is owned by the app's runtime account on behalf of an opaque, caller-scoped participant id; (b) every read and write is filtered by that participant id; (c) no IdP identity is required.

- Source: `ai-app-builder/docs/ADR/0007-cpt-app-ai-app-builder-adr-app-end-user-directory.md`

> The gear **MUST** ship the `chat-engine-webhook-adapter` backend plugin: an out-of-process HTTP backend per session type, with authentication, retry, timeout and circuit breaking owned by the adapter.

- Source: `ai-app-builder/docs/ADR/0008-cpt-app-ai-app-builder-adr-in-process-chat-backend.md`

> The gear **MUST** deliver `cpt-cf-chat-engine-fr-citations`: a citation record carrying source id, position and quoted span, where the record is (a) persisted with the message; (b) returned with the message; (c) removed with the message; (d) distinct per variant.

- Source: `ai-app-builder/docs/ADR/0009-cpt-app-ai-app-builder-adr-app-citation-store.md`

### From `developer-portal` (requested `p1`)

> The gear **MUST** persist per-part citations supplied by a webhook backend (source id, title, section, offset and quoted span) and return them with the message.

- Source: `developer-portal/docs/ADR/0013-cpt-app-developer-portal-adr-app-citation-store.md`

### From `helpdesk` (requested `p1`)

> The gear **MUST** define how a human operator takes over a session from an automated backend as a backend, with authorship recorded per message and the prior history preserved.

- Source: `helpdesk/docs/ADR/0004-cpt-app-helpdesk-adr-app-presence-router.md`

### From `helpdesk` (requested `p3`)

> `chat-engine` **MUST** record in its requirements whether the session contract offers a merge or message-copy operation that preserves each message's author and timestamp and records its origin session.

- Source: `helpdesk/docs/ADR/0016-cpt-app-helpdesk-adr-link-not-migrate-merge.md`

### From `itsm-assets` (requested `p1`)

> The gear **MUST** persist per-part citations supplied by a webhook backend (target id, title, location and offset) and return them with the message.

- Source: `itsm-assets/docs/ADR/0012-cpt-app-itsm-assets-adr-app-citation-store.md`

### From `itsm-assets` (requested `p2`)

> The gear **MUST** support sessions with at least two participants, each able to read and write with gear-recorded authorship. It **MUST** support archiving a session and a per-tenant retention policy that deletes it.

- Source: `itsm-assets/docs/ADR/0011-cpt-app-itsm-assets-adr-app-chat-relay.md`

### From `knowledge-assistant` (requested `p1`)

> The gear **MUST** persist per-part citations supplied by a webhook backend (document id, title, location and offset, URL). It **MUST** return them with the message and with each variant.

- Source: `knowledge-assistant/docs/ADR/0011-cpt-app-knowledge-assistant-adr-app-citation-store.md`
