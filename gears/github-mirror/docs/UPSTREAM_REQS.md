<!-- CONFLUENCE_TITLE: [GitHub Mirror]: Upstream Requirements -->

# UPSTREAM_REQS — GitHub Mirror

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `app-hosting` (requested `p1`)

> The gear **MUST** serve the file tree of a mirrored repository at a given commit SHA (an archive or a contents read), under the credential the repository is bound to, with a size bound that `github-mirror` **MUST** declare in its DESIGN; an archive over the bound **MUST** fail with an error the caller can distinguish.

- Source: `app-hosting/docs/ADR/0001-cpt-app-app-hosting-adr-app-source-fetch.md`

> The gear **MUST** ingest GitHub webhook deliveries for mirrored repositories, verify their signature, deduplicate them by delivery id, refresh the affected entities, and publish one change event per delivery that consumers can subscribe to.

- Source: `app-hosting/docs/ADR/0002-cpt-app-app-hosting-adr-app-webhook-receiver.md`

### From `app-hosting` (requested `p2`)

> The gear **MUST** scope repository visibility inside a tenant to groups, so a principal lists only the repositories of its groups.

- Source: `app-hosting/docs/ADR/0011-cpt-app-app-hosting-adr-app-team-filtering.md`

### From `automation-hub` (requested `p2`)

> The gear **MUST** read repository file contents. It **MUST** offer write-back of files (commit or pull request), so an app can keep workflow definitions in Git.

- Source: `automation-hub/docs/ADR/0014-cpt-app-automation-hub-adr-export-import-source-control.md`

### From `developer-portal` (requested `p1`)

> The gear **MUST** serve the content of a repository file at a given path and commit (or the default-branch head), and list a directory's entries, under the tenant's credential binding. It **MUST** return the commit identity of what it served.

- Source: `developer-portal/docs/ADR/0001-cpt-app-developer-portal-adr-app-descriptor-fetcher.md`

> `github-mirror` **MUST** accept a sub-tenant scope. The scope is a set of repositories or a group reference resolved from the caller's security context. The gear **MUST** apply the scope to every read, listing and count. An object outside the scope **MUST** be absent, not forbidden.

- Source: `developer-portal/docs/ADR/0002-cpt-app-developer-portal-adr-app-team-visibility-filter.md`

### From `helpdesk` (requested `p2`)

> The gear **MUST** ingest GitHub webhooks, or offer a push/refresh subscription, so that issue state, label and assignee changes reach consumers within five minutes. Until then it **MUST** document the expected polling interval. It **MUST** expose each entity's last-synced time.

- Source: `helpdesk/docs/ADR/0006-cpt-app-helpdesk-adr-scheduled-github-sync.md`
