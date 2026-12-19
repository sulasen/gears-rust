<!-- CONFLUENCE_TITLE: [Construct]: Upstream Requirements -->

# UPSTREAM_REQS — Construct

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `crm` (requested `p1`)

> The gear **MUST** support subjects that never sign in — external contacts of a tenant — with their rights exercised through a tenant-designated controller channel, and **MUST** provide organization profile types.

- Source: `crm/docs/ADR/0011-cpt-app-crm-adr-contact-profiles-admin-mediated.md`

### From `helpdesk` (requested `p2`)

> The gear **MUST** support organization subject types, so that an organization's facts (tier, region, products, industry) can be stored and read with the same origin and access rules as person facts.

- Source: `helpdesk/docs/ADR/0009-cpt-app-helpdesk-adr-org-profile-resource.md`

### From `hr-people` (requested `p2`)

> The gear **MUST** support a tenant-scoped query of subjects by fact category and value, returning only facts in categories the caller may read.

- Source: `hr-people/docs/ADR/0005-cpt-app-hr-people-adr-app-directory-index.md`
