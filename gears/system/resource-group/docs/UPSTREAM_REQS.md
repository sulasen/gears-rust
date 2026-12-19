<!-- CONFLUENCE_TITLE: [Resource Group]: Upstream Requirements -->

# UPSTREAM_REQS — Resource Group

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `app-hosting` (requested `p2`)

> The gear **MUST** carry a role attribute on a membership link and return it with membership queries.

- Source: `app-hosting/docs/ADR/0011-cpt-app-app-hosting-adr-app-team-filtering.md`

### From `corporate-lms` (requested `p1`)

> The gear **MUST** support a role attribute on a membership link. It **MUST** return a subject's memberships with their roles, including those inherited from ancestor groups.

- Source: `corporate-lms/docs/ADR/0004-cpt-app-corporate-lms-adr-app-role-grants.md`

### From `hr-people` (requested `p2`)

> The gear **MUST** offer a membership query that includes the members of descendant groups, and **MUST** allow a membership link to carry a role attribute.

- Source: `hr-people/docs/ADR/0004-cpt-app-hr-people-adr-app-derived-subtree-and-roles.md`

### From `knowledge-assistant` (requested `p2`)

> `resource-group` **MUST** synchronize group membership from an external directory or a source container ACL within 15 minutes.

- Source: `knowledge-assistant/docs/ADR/0001-cpt-app-knowledge-assistant-adr-app-source-connectors.md`
