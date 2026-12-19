<!-- CONFLUENCE_TITLE: [Task Engine]: Upstream Requirements -->

# UPSTREAM_REQS — Task Engine

Inbound requirements other gears and applications place on this gear.

## Requests from the app specs (2026-12-19)

The 16 app specifications in `gears-apps` build against this gear; these are the obligations they place on it,
each taken from a gap ADR's More Information (the ADR stays the requirement's home). Requesting app in parentheses.

### From `ai-app-builder` (requested `p1`)

> The gear **MUST** execute a declared directed graph of typed steps as one durable run: (a) per-step state and outputs; (b) branching on step outputs; (c) bounded iteration; (d) per-step retry and timeout; (e) cancellation; (f) a per-step trace readable while the run is in flight.

- Source: `ai-app-builder/docs/ADR/0001-cpt-app-ai-app-builder-adr-app-workflow-engine.md`

> The gear **MUST** deliver `cpt-cf-task-engine-fr-wait-input`. A task **MUST** wait durably for an external input for a configurable period of at least 72 hours without holding a worker. It **MUST** resume exactly once on the first valid submission, with idempotent resubmission. It **MUST** fail with a typed timeout reason when the period elapses.

- Source: `ai-app-builder/docs/ADR/0002-cpt-app-ai-app-builder-adr-app-human-input-pause.md`

### From `app-hosting` (requested `p2`)

> The gear **MUST** provide recurring schedules: a cron expression with a time zone, one task per slot with the slot in its identity, and a declared missed-slot policy.

- Source: `app-hosting/docs/ADR/0008-cpt-app-app-hosting-adr-app-scheduler.md`

### From `automation-hub` (requested `p1`)

> The gear **MUST** support a fairness dimension below the tenant (for example a group carried on the task), so one group's backlog cannot starve another group of the same tenant.

- Source: `automation-hub/docs/ADR/0005-cpt-app-automation-hub-adr-team-budget-bridge.md`

> The gear **MUST** define a payload contract for inputs, context and outputs above 64 KiB — by reference to an external object with digest and size — with a declared maximum.

- Source: `automation-hub/docs/ADR/0006-cpt-app-automation-hub-adr-payload-offload.md`

> The gear **MUST** provide task checkpoints and event wait conditions at P1, so a task can park on an external event (such as a resume call) for up to 7 days without holding a worker and resume from its checkpoint.

- Source: `automation-hub/docs/ADR/0007-cpt-app-automation-hub-adr-app-orchestrator.md`

> `task-engine` **MUST** support a recurring task with a stated cadence and time zone, **MUST** deliver each occurrence at most once across replicas, and **MUST** report a missed occurrence to the task owner with the occurrence time. The app **MUST** be able to disable a schedule without deleting its definition.

- Source: `automation-hub/docs/ADR/0019-cpt-app-automation-hub-adr-schedules-on-serverless-runtime.md`

### From `corporate-lms` (requested `p2`)

> The gear **MUST** support recurring schedules (cron or interval) per tenant that fire at most once per slot and survive worker failover.

- Source: `corporate-lms/docs/ADR/0012-cpt-app-corporate-lms-adr-leader-deadline-scheduler.md`

> The gear **MUST** support conditional control flow in task graphs, branching on task results.

- Source: `corporate-lms/docs/ADR/0015-cpt-app-corporate-lms-adr-app-gradebook-completion-engine.md`

### From `crm` (requested `p1`)

> The gear **MUST** run recurring schedules per tenant and subject: an interval or cron expression creating one task per occurrence, with a dedup identity so that occurrences never overlap. Schedules **MUST** survive restarts.

- Source: `crm/docs/ADR/0010-cpt-app-crm-adr-self-rescheduling-sync.md`

### From `e-signature` (requested `p2`)

> The gear **MUST** deliver `cpt-cf-task-engine-fr-recurring`: a schedule with a first run time, a fixed interval, an end bound (time or count), tenant scope and tags, cancellable by id or by tag, that counts as one deferred item against the tenant's limit.

- Source: `e-signature/docs/ADR/0008-cpt-app-e-signature-adr-chained-reminder-tasks.md`

### From `helpdesk` (requested `p2`)

> The gear **MUST** support assignment that considers worker availability and load (presence with a TTL, least-busy or round-robin selection) within a queue.

- Source: `helpdesk/docs/ADR/0004-cpt-app-helpdesk-adr-app-presence-router.md`

> The gear **MUST** support SLA deadlines expressed in business time against a referenced calendar (timezone, working days, working hours, holidays), or an explicit pause/resume of the SLA clock that keeps the remaining duration.

- Source: `helpdesk/docs/ADR/0005-cpt-app-helpdesk-adr-app-sla-clock.md`

### From `helpdesk` (requested `p3`)

> The gear **MUST** support a fairness dimension that the app sets on each work item (a tag on the work item satisfies this). Alternatively, the gear **MUST** document the provider pattern in which one tenant's queue serves many customer tenants.

- Source: `helpdesk/docs/ADR/0014-cpt-app-helpdesk-adr-org-fairness-tags.md`

### From `hr-people` (requested `p1`)

> The gear **MUST** let a task be assigned to a person or to a role within a tenant, be listed for that assignee, and be completed with human input by an authorized assignee.

- Source: `hr-people/docs/ADR/0002-cpt-app-hr-people-adr-app-tasks-and-approvals.md`

### From `hr-people` (requested `p2`)

> The gear **MUST** accept a deadline or delayed start expressed in working days against a named business calendar, and **MUST** re-evaluate scheduled times when that calendar changes.

- Source: `hr-people/docs/ADR/0012-cpt-app-hr-people-adr-app-working-day-calendar.md`

### From `itsm-assets` (requested `p2`)

> The gear **MUST** let a task wait on an event, on a person's input and on its children, and **MUST** provide recurring schedules whose occurrences carry derived idempotency keys. The gear **MUST** report each missed occurrence to the schedule's owner as a ticket, event or log entry.

- Source: `itsm-assets/docs/ADR/0005-cpt-app-itsm-assets-adr-timer-waits-app-scheduler.md`
