<!-- CONFLUENCE_TITLE: [Credstore]: Upstream Requirements -->

# UPSTREAM_REQS — Credstore

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `app-hosting` (requested `p1`)

> The gear **MUST** provide a workload-injection path. The gear **MUST** allow a workload identity to be granted read of named records. The gear **MUST** resolve references in a workload definition at start time. The gear **MUST** audit each resolution. The value **MUST NOT** pass through the caller.

- Source: `app-hosting/docs/ADR/0004-cpt-app-app-hosting-adr-apply-time-secret-injection.md`

### From `app-hosting` (requested `p2`)

> The platform **MUST** provide a certificate lifecycle — ACME issuance, storage of certificate and key, renewal ahead of expiry and expiry events — for names inside the company's base domain; whether `credstore`, `oagw` or a new certificate gear owns it is the gears' decision.

- Source: `app-hosting/docs/ADR/0009-cpt-app-app-hosting-adr-app-acme.md`

### From `automation-hub` (requested `p1`)

> The gear **MUST** support a project-like scope below the tenant (a group of users and service accounts) on a credential record. It **MUST** carry an execution identity (for example workflow and run) in authorization and audit.

- Source: `automation-hub/docs/ADR/0012-cpt-app-automation-hub-adr-team-credential-prefix.md`

### From `crm` (requested `p1`)

> The gear **MUST** let an owner grant a named service account read access to one of their `private` credentials. The grant **MUST** be revocable by the owner and removed when the owner is deprovisioned.

- Source: `crm/docs/ADR/0009-cpt-app-crm-adr-app-mailbox-token-refresh.md`

### From `e-signature` (requested `p2`)

> The gear **MUST** offer a sign operation on a credential of a key-bearing type: the caller supplies a digest and an algorithm and receives a signature and the value version used, under a distinct PDP action, without the private key ever being returned; a type trait **MUST** be able to mark such credentials non-exportable so that a plain secret read of them is refused.

- Source: `e-signature/docs/ADR/0003-cpt-app-e-signature-adr-in-memory-sealing-key.md`
