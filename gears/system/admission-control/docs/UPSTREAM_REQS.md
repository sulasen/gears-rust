<!-- CONFLUENCE_TITLE: [Admission Control]: Upstream Requirements -->

# UPSTREAM_REQS — Admission Control

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `app-hosting` (requested `p2`)

> The gear **MUST** carry obligations and request modifications from the engine back to the enforcing gear and apply them before the write.

- Source: `app-hosting/docs/ADR/0012-cpt-app-app-hosting-adr-app-guardrails.md`

### From `automation-hub` (requested `p1`)

> The gear **MUST** offer a remote admission surface with the same fail-closed semantics as the in-process client, so an app that is not co-located with the gate can obtain a decision.

- Source: `automation-hub/docs/ADR/0009-cpt-app-automation-hub-adr-in-process-deploy-gate.md`
