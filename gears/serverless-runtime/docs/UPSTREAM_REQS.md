<!-- CONFLUENCE_TITLE: [Serverless Runtime]: Upstream Requirements -->

# UPSTREAM_REQS — Serverless Runtime

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `ai-app-builder` (requested `p1`)

> The gear **MUST** offer Python and Node.js function runtimes with a declared, fixed package set and a hard per-invocation timeout, and a `secret_ref` binding by which a function uses a `credstore` credential without the value appearing in its definition, inputs, outputs or logs.

- Source: `ai-app-builder/docs/ADR/0010-cpt-app-ai-app-builder-adr-python-only-code-nodes.md`

> The gear **MUST** enforce a per-tenant outbound domain allowlist on every function invocation before any connection is made, report a typed denial, and cap the response size returned to the caller.

- Source: `ai-app-builder/docs/ADR/0011-cpt-app-ai-app-builder-adr-runtime-egress-allowlist.md`

### From `automation-hub` (requested `p1`)

> The gear **MUST** ship a JavaScript runtime adapter, then a Python adapter. It **MUST** declare its supported language set. Each invocation **MUST** have per-invocation timeout and memory limits, no filesystem or socket access and a read-only environment.

- Source: `automation-hub/docs/ADR/0004-cpt-app-automation-hub-adr-app-javascript-adapter.md`

> The gear **MUST** declare a numeric invocation payload limit in its contract.

- Source: `automation-hub/docs/ADR/0006-cpt-app-automation-hub-adr-payload-offload.md`

### From `automation-hub` (requested `p2`)

> The gear **MUST** ship the runtime plugin for its Workflow type, executing branches, loops, waits and child workflows as one durable state machine.

- Source: `automation-hub/docs/ADR/0007-cpt-app-automation-hub-adr-app-orchestrator.md`

> The gear **MUST** declare a numeric invocation payload limit.

- Source: `automation-hub/docs/ADR/0015-cpt-app-automation-hub-adr-app-size-caps.md`

### From `product-analytics` (requested `p1`)

> The gear **MUST** support synchronous batched invocation of a function over a list of items with per-item results and per-item time limits, at ≥ 10,000 items/s per deployment with ≤ 5 ms overhead per item, and **MUST** isolate tenants so that one tenant's executions cannot raise another tenant's latency.

- Source: `product-analytics/docs/ADR/0012-cpt-app-product-analytics-adr-batched-transformation-invocation.md`
