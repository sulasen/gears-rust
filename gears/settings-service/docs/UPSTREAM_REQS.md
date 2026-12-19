<!-- CONFLUENCE_TITLE: [Settings Service]: Upstream Requirements -->

# UPSTREAM_REQS — Settings Service

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `corporate-lms` (requested `p2`)

> The gear **MUST** support values scoped to an app-declared subject below the tenant, such as a course, cascading from the tenant's value with locks and a source trace.

- Source: `corporate-lms/docs/ADR/0014-cpt-app-corporate-lms-adr-course-policy-on-resource.md`

### From `e-signature` (requested `p2`)

> The gear **MUST** deliver `cpt-cf-settings-service-fr-file-valued-settings` and `cpt-cf-settings-service-fr-anonymous-exposable`, so that a tenant's logo is a file-valued override and its brand values are readable without authentication for that tenant.

- Source: `e-signature/docs/ADR/0013-cpt-app-e-signature-adr-branding-in-signing-session.md`

### From `helpdesk` (requested `p3`)

> The gear **MUST** decide whether anonymous read of exposable values (for example portal branding) ships.

- Source: `helpdesk/docs/ADR/0013-cpt-app-helpdesk-adr-authenticated-only.md`

### From `hr-people` (requested `p3`)

> The gear **MUST** hold tenant-scoped business calendars (weekends and holidays) as typed values that other gears can read.

- Source: `hr-people/docs/ADR/0012-cpt-app-hr-people-adr-app-working-day-calendar.md`
