# oop-harness

Shared multi-process test harness for out-of-process (OoP) gears (epic #6226, issue #6291).
A Rust library, used as a `dev-dependency`; `publish = false`.

It owns what is the same for every gear: choosing the executables under test, allocating
loopback addresses, spawning and supervising child processes, capturing their logs, polling
readiness with a bounded deadline, and declaring a topology of two or more executables. A gear keeps its own config, fixtures and assertions in a thin layer on top.

The helpers never wait for a fixed time (they poll with a deadline). With `Readiness::LogEvent`
and `Readiness::BoundHttp`, a child that exits before it is ready fails the start with its
captured log instead of hanging it. `Readiness::Live`, the default, checks the child only once,
right after the spawn, so it misses a later crash; a `Readiness::Custom` probe has to check the
process itself (`Process::require_live`).

Conventions the crate does not check: processes listen on loopback only, and their addresses
come from `ports`. A gear's config builder is responsible for both; `Topology` starts what the
config says. Only `Process::bound_http` (and so `Readiness::BoundHttp`) rejects an address
other than `127.0.0.1`.

## Modules

| Module | Use |
|---|---|
| `binary` | `validated_env_path(var)` (absolute, existing, executable), `env_path(var, purpose)` (set only) |
| `ports` | `ephemeral()` (`127.0.0.1:0`, the child reports its bound address), `free_loopback_addr()` |
| `home` | `Home` (temp dir with one sub-directory per process), `write_config`, `read_config` |
| `process` | `Process::spawn(cmd, log_dir, name, ProcessOptions)`, `clean_command(bin)`; `stop`, `terminate`, `finish`, `exited`, `require_live`, `require_owned`, `verify_identity`, `safe_log`, `log_events`, `find_event`, `bound_http`, `log_path`. Secrets (`Topology::secrets` for every node, `ProcessOptions::secrets` per node) make `safe_log`, and the accessors built on it, fail when one reaches a log. `log_path` gives the path of the raw, unscreened file: read the log through `safe_log` |
| `poll` | `until(what, deadline, probe)`; the shared `STARTUP`, `CALL`, `REAP`, `RECHECK` bounds |
| `readiness` | `http_client()`, `readyz(client, base)`, `until_ready(process, base)`, `flight_control_admitted(core, client, token, &AdmissionChecks)`, `resolve_grpc_service` (asserts the host resolves to itself) |
| `directory` | `resolve_rest`, `resolve_grpc` (return what the directory answered, `None` for `NOT_FOUND`), `instances`; all with the platform token |
| `flight_control` | The `test-flight-control --features event-broker` host: `config`, `node` (pinned listeners, admission readiness, publishes `grpc` and `gateway`), `platform_auth`, `ADMISSION`, the tenant fixture identity |
| `matrix` | The per-gear scenario matrix: `GearUnit`, `Scenario`, `Credential`, `Outcome`, `run`, and the `oop_matrix!` macro |
| `topology` | `Topology`, `NodeSpec`, `Readiness`, `Running`: N processes, `after` ordering, config built from the endpoints earlier nodes published, `restart` (endpoints must be unchanged), `stop`, `logs`, `shutdown` |
| `failure` | `catch_panics`, `render_logs`, `print_report`: print every process log when a scenario fails or panics |

## Declaring a topology

```rust
let token = "per-run-platform-secret".to_owned(); // the platform-plane internal token
let mut running = Topology::new()?
    .secrets([token.as_str()]) // screened out of every node's log
    .node(NodeSpec::new("host", binary::validated_env_path("E2E_FLIGHT_CONTROL_BINARY")?)
        .config(move |_ctx, dir| Ok(host_config(dir, &token)))      // gear-specific
        .args(["run"])
        .ready(Readiness::custom(move |process, _ctx| Box::pin(async move {
            let client = readiness::http_client()?;
            let checks = AdmissionChecks { label: "host", registry_entities: &[], grpc_services: &[] };
            let a = readiness::flight_control_admitted(process, &client, &token, &checks).await?;
            Ok([("grpc".into(), a.grpc), ("gateway".into(), a.gateway.to_string())].into())
        }))))
    .node(NodeSpec::new("gear", binary::validated_env_path("E2E_BINARY")?)
        .after(["host"])
        .env_from("TOOLKIT_DIRECTORY_ENDPOINT", |ctx| Ok(ctx.endpoint("host", "grpc")?.to_owned()))
        .config(|ctx, dir| Ok(gear_config(dir, ctx.endpoint("host", "gateway")?)))
        .args(["run"])
        .ready(Readiness::BoundHttp))
    .start().await?;
```

(The compiled version of this shape is the `no_run` doctest in `src/topology.rs`.)

`start` runs nodes in dependency order; a node that does not become ready within `STARTUP`
fails the start with its log. `Readiness` is `Live`, `LogEvent(message)`, `BoundHttp`
(publishes `http`) or `Custom`. The config file is written as `<node dir>/config.yaml` and
passed as `--config <path>` before `args`; put `CONFIG_PLACEHOLDER` (`{config}`) in `args` to
place the path elsewhere.

## Scenario matrix

Every 1.0 gear's out-of-process unit runs the same six scenarios against a Flight Control host
(`matrix::Scenario`, one test each):

| Scenario | Asserts |
|---|---|
| `ready_and_resolvable` | `/readyz` reports ready; the directory resolves the gear to its advertised endpoint and lists an instance |
| `consumer_call` | the test process, as a consumer in another process, calls the gear's contract through the gear's own client at the resolved endpoint and is served |
| `refuses_bad_credentials` | no credential, a platform token nobody accepts, and the valid credential of the other plane are each refused (`401` / `UNAUTHENTICATED`); a valid call still succeeds. A unit whose listener has no platform-plane route drops the wrong-platform probe (`GearUnit::refusals`; Event Broker does) |
| `recovers_from_gear_restart` | SIGKILL, then restart on the same address: the consumer's existing client is served again within `RECOVERY`, readiness and the directory entry return |
| `graceful_shutdown` | SIGTERM: clean exit within `SHUTDOWN` (gears set `oop_http.drain_timeout_secs: DRAIN_TIMEOUT_SECS`), then the gear no longer resolves and is not listed |
| `survives_flight_control_restart` | Flight Control is killed and restarted on its pinned addresses; the directory comes back empty, the same gear process registers again (logs `REREGISTERED`) and keeps serving |

The topology is two processes: the `test-flight-control` executable built with its
`event-broker` profile (`E2E_FLIGHT_CONTROL_BINARY`; directory lease shortened to `LEASE_TTL`)
and the gear. Credentials are per run and screened out of every log. On failure every process
log is printed. Instances live in `testing/e2e/oop-matrix/tests/`, one file per unit, behind
that crate's `process-tests` feature; `make test-oop-matrix` builds the executables and runs
them (CI: the `e2e-event-broker-process` job in `.github/workflows/e2e.yml`).

| Unit | File | Executable | Plane of the consumer call |
|---|---|---|---|
| Event Broker | `tests/event_broker.rs` | `cf-gears-event-broker-server --e2e-flight-control` (`E2E_EVENT_BROKER_BINARY`) | tenant: `RestBroker::list_consumer_groups` with the fixture bearer |
| Cluster | `tests/cluster.rs` | `cluster-oop` (`E2E_CLUSTER_BINARY`) | platform: `RemoteClusterClient` cache put and get with the platform token |

### Adding a gear to the matrix

1. Add `testing/e2e/oop-matrix/tests/<gear>.rs` and a `[[test]]` entry with
   `required-features = ["process-tests"]` in that crate's `Cargo.toml` (plus the gear's SDK as a
   dev-dependency).
2. Implement `matrix::GearUnit` for a struct that pins its listeners in its constructor
   (`ports::free_loopback_addr`):
   - `node`: a `NodeSpec` named `matrix::GEAR` with the gear's config (`oop_http.listen_addr`,
     `allow_loopback_advertise`, `internal_auth: fixture.platform_auth()`,
     `drain_timeout_secs: DRAIN_TIMEOUT_SECS`, clients pointed at
     `ctx.endpoint(flight_control::NODE, "gateway")`). The matrix adds the ordering,
     `TOOLKIT_DIRECTORY_ENDPOINT` and the `/readyz` readiness.
   - `readyz_base`, `gear_name`, `locator` (`Rest { gear }` or `Grpc { service }`) and
     `advertised` (what the directory must resolve to); override `refusals` only to drop a
     probe that cannot reach the check it names, and say why.
   - `consumer` (the gear's client, built once and reused across restarts) and `call`, which
     carries the requested `Credential` and classifies the answer with `Outcome::from_http` or
     `Outcome::from_grpc`.
3. End the file with `oop_harness::oop_matrix!(MyGear::new()?);`.
4. Build the executable in `test-oop-matrix` (`gears-rust.mk`), pass its path in a
   `E2E_<GEAR>_BINARY` variable and add `--test <gear>`.
5. If the gear needs Flight Control to host something more (a policy, a registry rule), extend
   `flight_control::config` rather than patching it per gear.

Units still to add: the AuthZ plane (authz-resolver, tenant-resolver, resource-group),
account-management, CredStore v2 and OAGW, as each gets its out-of-process executable.

## Gear-specific process tests

Scenarios beyond the matrix (a gear's own wiring, refusal paths, role splits) stay in the
gear's test tree:

1. Add `oop-harness = { workspace = true }` to the gear's `[dev-dependencies]`.
2. Select binaries with `binary::validated_env_path` (Make sets the variables; see
   `test-event-broker-cutover*` in `gears-rust.mk`).
3. Write the gear's config builders and fixtures in the gear's test tree.
4. Build the `Topology` per scenario; assert; on failure print `running.logs()`.
5. Wire a Make target and the `e2e.yml` job like the Event Broker ones.

The Event Broker suite (`gears/system/event-broker/event-broker-server/tests/common/cutover.rs`)
is the first user: it keeps the broker config, the owner and unknown bearer fixtures,
registry documents and EB assertions, and uses this crate for everything else, including
the Core config (`flight_control::config`). It drives the
lower-level `Process` API because its tests start, stop and re-start the broker with differing
arguments inside one test.

## Tests

`cargo nextest run -p oop-harness` runs unit tests with `/bin/sh` standing in for executables
(unix only).
