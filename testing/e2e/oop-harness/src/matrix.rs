//! The per-gear scenario matrix (issue #6291): one set of scenarios that every
//! out-of-process unit of a 1.0 gear runs against a Flight Control host.
//!
//! A gear plugs in by implementing [`GearUnit`] (its node, its directory
//! entry and one consumer call made with a chosen credential) and expanding
//! [`oop_matrix!`](crate::oop_matrix), which declares one test per
//! [`Scenario`]. Everything else (the Flight Control host, pinned loopback
//! ports, the per-run credentials, the directory questions, restarts, bounds
//! and the failure report) is here.
//!
//! The consumer is the test process itself: it calls the gear through the
//! gear's own client (SDK or generated stub) at the endpoint the directory
//! resolved, so each call crosses a process boundary.

use std::time::{Duration, Instant};

use anyhow::{Context as _, Result, bail, ensure};
use serde_json::Value;
use tokio::time::sleep;

use crate::binary;
use crate::directory;
use crate::failure::{catch_panics, print_report};
use crate::flight_control::{self, Listeners, NODE as FLIGHT_CONTROL};
use crate::poll::RECHECK;
use crate::readiness;
use crate::topology::{NodeSpec, Readiness, Running, Topology};

/// The node name of the gear under test.
pub const GEAR: &str = "gear";
/// The variable naming the Flight Control executable
/// (`test-flight-control`, built with its `event-broker` profile).
pub const FLIGHT_CONTROL_BINARY: &str = "E2E_FLIGHT_CONTROL_BINARY";
/// Directory lease the host grants: renewals every two seconds, so a lost
/// registration comes back within a few seconds.
pub const LEASE_TTL: &str = "6s";
/// Bound on the consumer recovering, and on a registration appearing or
/// disappearing in the directory.
pub const RECOVERY: Duration = Duration::from_secs(30);
/// Bound on a clean exit after SIGTERM. A gear sets its
/// `oop_http.drain_timeout_secs` below it (see [`DRAIN_TIMEOUT_SECS`]).
pub const SHUTDOWN: Duration = crate::poll::REAP;
/// The drain timeout a gear configures, so its shutdown fits [`SHUTDOWN`].
pub const DRAIN_TIMEOUT_SECS: u64 = 2;
/// The toolkit message logged when the directory had forgotten a record and the
/// process registered it again.
pub const REREGISTERED: &str = "re-registered with the directory after a NOT_FOUND heartbeat";

/// The scenarios every gear runs; one test each.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Scenario {
    /// The gear starts against Flight Control, `/readyz` reports ready, and the
    /// directory resolves the gear to its advertised endpoint.
    ReadyAndResolvable,
    /// A consumer in another process calls the gear's contract with a valid
    /// credential and succeeds.
    ConsumerCall,
    /// A call without a credential, with a platform credential the topology
    /// does not accept, and with the valid credential of the other plane is
    /// refused (`401` / `UNAUTHENTICATED`); see [`GearUnit::refusals`].
    RefusesBadCredentials,
    /// The gear is killed and started again: the consumer's existing client
    /// recovers within [`RECOVERY`], readiness and the directory entry return.
    RecoversFromGearRestart,
    /// SIGTERM: the gear exits cleanly within [`SHUTDOWN`] and leaves the
    /// directory.
    GracefulShutdown,
    /// Flight Control is killed and started again on the same addresses while
    /// the gear runs: the gear (same process) registers again with the empty
    /// directory and keeps serving its consumer.
    SurvivesFlightControlRestart,
}

impl Scenario {
    /// The scenario's test name.
    #[must_use]
    pub fn name(self) -> &'static str {
        match self {
            Self::ReadyAndResolvable => "ready_and_resolvable",
            Self::ConsumerCall => "consumer_call",
            Self::RefusesBadCredentials => "refuses_bad_credentials",
            Self::RecoversFromGearRestart => "recovers_from_gear_restart",
            Self::GracefulShutdown => "graceful_shutdown",
            Self::SurvivesFlightControlRestart => "survives_flight_control_restart",
        }
    }
}

/// Which credential a consumer call carries.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Credential {
    /// The credential the gear's contract requires: the tenant bearer for a
    /// tenant-plane gear, the platform token for a platform-plane gear.
    Valid,
    /// No credential at all.
    Missing,
    /// A platform-plane token the topology does not accept
    /// ([`Fixture::wrong_platform_token`]), and nothing else.
    WrongPlatform,
    /// Only the valid credential of the other plane: the platform token on a
    /// tenant-plane call, the tenant bearer on a platform-plane call.
    OtherPlane,
}

/// What a consumer call observed.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Outcome {
    /// The gear served the call.
    Accepted,
    /// The gear refused the credential: HTTP `401` or gRPC `UNAUTHENTICATED`.
    Refused,
    /// Anything else, described (status, error).
    Failed(String),
}

impl Outcome {
    /// Classifies an HTTP status.
    #[must_use]
    pub fn from_http(status: reqwest::StatusCode) -> Self {
        if status.is_success() {
            Self::Accepted
        } else if status == reqwest::StatusCode::UNAUTHORIZED {
            Self::Refused
        } else {
            Self::Failed(format!("HTTP {status}"))
        }
    }

    /// Classifies a gRPC result.
    pub fn from_grpc<T>(result: &Result<T, tonic::Status>) -> Self {
        match result {
            Ok(_) => Self::Accepted,
            Err(status) if status.code() == tonic::Code::Unauthenticated => Self::Refused,
            Err(status) => Self::Failed(format!("gRPC {:?}: {}", status.code(), status.message())),
        }
    }
}

/// Where the directory lists the gear.
#[derive(Debug, Clone)]
pub enum Locator {
    /// A REST gear, resolved by its directory gear name.
    Rest {
        /// The directory gear name.
        gear: String,
    },
    /// A gRPC contract, resolved by its service name.
    Grpc {
        /// The fully qualified gRPC service name.
        service: String,
    },
}

/// The per-run credentials of one topology. Every value is registered as a
/// topology secret, so a process log that carries one fails the test.
#[allow(
    clippy::struct_field_names,
    reason = "each field is a token; the suffix says so at every use"
)]
pub struct Fixture {
    /// The platform-plane shared secret Flight Control and the gear use.
    pub platform_token: String,
    /// The tenant bearer Flight Control authenticates as
    /// [`flight_control::OWNER_SUBJECT`] in [`flight_control::OWNER_TENANT`].
    pub owner_token: String,
    /// A platform-plane token nobody accepts.
    pub wrong_platform_token: String,
}

// Hand-written so a token can never reach a `{:?}` print.
impl std::fmt::Debug for Fixture {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Fixture").finish_non_exhaustive()
    }
}

impl Fixture {
    fn new() -> Self {
        Self {
            platform_token: uuid::Uuid::new_v4().to_string(),
            owner_token: uuid::Uuid::new_v4().to_string(),
            wrong_platform_token: uuid::Uuid::new_v4().to_string(),
        }
    }

    /// The `internal_auth` section for the gear's config.
    #[must_use]
    pub fn platform_auth(&self) -> Value {
        flight_control::platform_auth(&self.platform_token)
    }
}

/// One out-of-process unit of a gear, as the matrix drives it.
///
/// The unit allocates its own loopback addresses (with
/// [`crate::ports::free_loopback_addr`]) when it is built, so a restart brings
/// it back on the same ones.
#[allow(
    async_fn_in_trait,
    reason = "test-only trait, used with concrete types on one runtime; no Send bound is needed"
)]
pub trait GearUnit {
    /// The consumer-side client, built once per test and reused across
    /// restarts.
    type Consumer;

    /// The gear process, without readiness and ordering: the matrix starts it
    /// after Flight Control, sets `TOOLKIT_DIRECTORY_ENDPOINT`, and waits for
    /// [`Self::readyz_base`]. Its config builder reads the host's endpoints
    /// from the context ([`FLIGHT_CONTROL`] publishes `grpc` and `gateway`).
    fn node(&self, fixture: &Fixture) -> Result<NodeSpec>;

    /// Base URL of the gear's `OoP` HTTP listener (`/readyz` lives there).
    fn readyz_base(&self) -> String;

    /// The directory gear name.
    fn gear_name(&self) -> &str;

    /// What the directory resolves for the gear.
    fn locator(&self) -> Locator;

    /// The endpoint the directory must resolve [`Self::locator`] to.
    fn advertised(&self) -> String;

    /// The credentials [`Scenario::RefusesBadCredentials`] must see refused.
    ///
    /// All three by default. A gear whose listener serves no platform-plane
    /// route drops [`Credential::WrongPlatform`]: on a tenant route a wrong
    /// platform token is refused for the missing bearer, so the probe would
    /// pass without reaching a platform check.
    fn refusals(&self) -> &'static [Credential] {
        &[
            Credential::Missing,
            Credential::WrongPlatform,
            Credential::OtherPlane,
        ]
    }

    /// Builds the consumer's client against the resolved `endpoint`.
    async fn consumer(&self, fixture: &Fixture, endpoint: &str) -> Result<Self::Consumer>;

    /// One call through the gear's contract carrying `credential`. A transport
    /// failure is an `Err`; an answer is classified as an [`Outcome`].
    async fn call(
        &self,
        fixture: &Fixture,
        consumer: &Self::Consumer,
        credential: Credential,
    ) -> Result<Outcome>;
}

/// Starts Flight Control and the gear, runs `scenario`, and prints every
/// process log when it fails or panics.
#[allow(unknown_lints, de1301_no_print_macros)] // the scenario timings go to the test runner's captured output
pub async fn run<G: GearUnit>(unit: G, scenario: Scenario) -> Result<()> {
    let started = Instant::now();
    let fixture = Fixture::new();
    let mut running = start(&unit, &fixture).await?;
    println!(
        "{}: topology ready in {} ms",
        scenario.name(),
        started.elapsed().as_millis()
    );
    let outcome = catch_panics(async {
        drive(&unit, &fixture, &mut running, scenario).await?;
        // No credential reached a process log.
        for node in [FLIGHT_CONTROL, GEAR] {
            running
                .process(node)?
                .safe_log()
                .with_context(|| format!("{node} log"))?;
        }
        Ok::<(), anyhow::Error>(())
    })
    .await;
    match outcome {
        Ok(Ok(())) => {
            println!(
                "{}: passed in {} ms",
                scenario.name(),
                started.elapsed().as_millis()
            );
            running.shutdown()
        }
        Ok(Err(error)) => {
            print_report(&mut std::io::stderr(), &running.logs());
            Err(error.context(format!("scenario {} failed", scenario.name())))
        }
        Err(payload) => {
            print_report(&mut std::io::stderr(), &running.logs());
            std::panic::resume_unwind(payload)
        }
    }
}

async fn start<G: GearUnit>(unit: &G, fixture: &Fixture) -> Result<Running> {
    let host = binary::validated_env_path(FLIGHT_CONTROL_BINARY)?;
    let listeners: Listeners = flight_control::pinned_listeners()?;
    let base = unit.readyz_base();
    let gear = unit
        .node(fixture)?
        .after([FLIGHT_CONTROL])
        .env_from("TOOLKIT_DIRECTORY_ENDPOINT", |ctx| {
            Ok(ctx.endpoint(FLIGHT_CONTROL, "grpc")?.to_owned())
        })
        .ready(Readiness::custom(move |process, _ctx| {
            let base = base.clone();
            Box::pin(async move {
                readiness::until_ready(process, &base).await?;
                Ok([("http".to_owned(), base)].into())
            })
        }));
    Topology::new()?
        .secrets([
            fixture.platform_token.as_str(),
            fixture.owner_token.as_str(),
            fixture.wrong_platform_token.as_str(),
        ])
        .node(flight_control::node(
            host,
            &fixture.platform_token,
            &fixture.owner_token,
            listeners,
            Some(LEASE_TTL),
        ))
        .node(gear)
        .start()
        .await
}

async fn drive<G: GearUnit>(
    unit: &G,
    fixture: &Fixture,
    running: &mut Running,
    scenario: Scenario,
) -> Result<()> {
    match scenario {
        Scenario::ReadyAndResolvable => ready_and_resolvable(unit, fixture, running).await,
        Scenario::ConsumerCall => consumer_call(unit, fixture, running).await,
        Scenario::RefusesBadCredentials => refuses_bad_credentials(unit, fixture, running).await,
        Scenario::RecoversFromGearRestart => {
            recovers_from_gear_restart(unit, fixture, running).await
        }
        Scenario::GracefulShutdown => graceful_shutdown(unit, fixture, running).await,
        Scenario::SurvivesFlightControlRestart => {
            survives_flight_control_restart(unit, fixture, running).await
        }
    }
}

/// What the directory currently resolves the gear to.
async fn resolve<G: GearUnit>(
    unit: &G,
    fixture: &Fixture,
    running: &Running,
) -> Result<Option<String>> {
    let directory = running.endpoint(FLIGHT_CONTROL, "grpc")?;
    match unit.locator() {
        Locator::Rest { gear } => {
            directory::resolve_rest(directory, &fixture.platform_token, &gear).await
        }
        Locator::Grpc { service } => {
            directory::resolve_grpc(directory, &fixture.platform_token, &service).await
        }
    }
}

/// Polls until the directory resolves the gear to its advertised endpoint.
async fn until_resolvable<G: GearUnit>(
    unit: &G,
    fixture: &Fixture,
    running: &mut Running,
) -> Result<String> {
    let advertised = unit.advertised();
    let limit = Instant::now() + RECOVERY;
    loop {
        running.process(GEAR)?.require_live()?;
        // A directory that is down or restarting answers with an error: retry.
        let last = match resolve(unit, fixture, running).await {
            Ok(Some(endpoint)) if endpoint == advertised => return Ok(endpoint),
            Ok(other) => format!("{other:?}"),
            Err(error) => format!("{error:#}"),
        };
        ensure!(
            Instant::now() < limit,
            "directory did not resolve {:?} to {advertised} within {RECOVERY:?}; last answer: {last}",
            unit.locator()
        );
        sleep(RECHECK).await;
    }
}

/// Polls the consumer with a valid credential until the gear serves it.
async fn until_accepted<G: GearUnit>(
    unit: &G,
    fixture: &Fixture,
    consumer: &G::Consumer,
) -> Result<Duration> {
    let started = Instant::now();
    loop {
        let last = match unit.call(fixture, consumer, Credential::Valid).await {
            Ok(Outcome::Accepted) => return Ok(started.elapsed()),
            Ok(other) => format!("{other:?}"),
            Err(error) => format!("{error:#}"),
        };
        ensure!(
            started.elapsed() < RECOVERY,
            "consumer did not recover within {RECOVERY:?}; last call: {last}"
        );
        sleep(RECHECK).await;
    }
}

async fn require_ready<G: GearUnit>(unit: &G) -> Result<()> {
    let client = readiness::http_client()?;
    ensure!(
        readiness::readyz(&client, &unit.readyz_base()).await?,
        "{}/readyz is not ready",
        unit.readyz_base()
    );
    Ok(())
}

async fn ready_and_resolvable<G: GearUnit>(
    unit: &G,
    fixture: &Fixture,
    running: &mut Running,
) -> Result<()> {
    require_ready(unit).await?;
    until_resolvable(unit, fixture, running).await?;
    let directory = running.endpoint(FLIGHT_CONTROL, "grpc")?.to_owned();
    let listed =
        directory::instances(&directory, &fixture.platform_token, unit.gear_name()).await?;
    ensure!(
        !listed.is_empty(),
        "the directory lists no instance of gear {}",
        unit.gear_name()
    );
    running.process(GEAR)?.require_owned()
}

async fn consumer_call<G: GearUnit>(
    unit: &G,
    fixture: &Fixture,
    running: &mut Running,
) -> Result<()> {
    let endpoint = until_resolvable(unit, fixture, running).await?;
    let consumer = unit.consumer(fixture, &endpoint).await?;
    let outcome = unit.call(fixture, &consumer, Credential::Valid).await?;
    ensure!(
        outcome == Outcome::Accepted,
        "a valid consumer call was not served: {outcome:?}"
    );
    running.process(GEAR)?.require_owned()
}

async fn refuses_bad_credentials<G: GearUnit>(
    unit: &G,
    fixture: &Fixture,
    running: &mut Running,
) -> Result<()> {
    let endpoint = until_resolvable(unit, fixture, running).await?;
    let consumer = unit.consumer(fixture, &endpoint).await?;
    for &credential in unit.refusals() {
        let outcome = unit.call(fixture, &consumer, credential).await?;
        ensure!(
            outcome == Outcome::Refused,
            "a call with credential {credential:?} was not refused: {outcome:?}"
        );
    }
    // The refusals came from a working gear, not a broken one.
    let outcome = unit.call(fixture, &consumer, Credential::Valid).await?;
    ensure!(
        outcome == Outcome::Accepted,
        "a valid call after the refusals was not served: {outcome:?}"
    );
    running.process(GEAR)?.require_owned()
}

#[allow(unknown_lints, de1301_no_print_macros)] // the recovery time goes to the test runner's captured output
async fn recovers_from_gear_restart<G: GearUnit>(
    unit: &G,
    fixture: &Fixture,
    running: &mut Running,
) -> Result<()> {
    let endpoint = until_resolvable(unit, fixture, running).await?;
    let consumer = unit.consumer(fixture, &endpoint).await?;
    until_accepted(unit, fixture, &consumer).await?;
    let before = running.process(GEAR)?.pid();
    running.stop(GEAR)?;
    if let Ok(Outcome::Accepted) = unit.call(fixture, &consumer, Credential::Valid).await {
        bail!("a call was served while the gear was down");
    }
    let restarted = Instant::now();
    running.restart(GEAR).await?;
    ensure!(
        running.process(GEAR)?.pid() != before,
        "the gear was not restarted"
    );
    let recovered = until_accepted(unit, fixture, &consumer).await?;
    println!(
        "gear ready again in {} ms; consumer recovered {} ms after readiness",
        restarted.elapsed().saturating_sub(recovered).as_millis(),
        recovered.as_millis()
    );
    require_ready(unit).await?;
    until_resolvable(unit, fixture, running).await?;
    running.process(GEAR)?.require_owned()
}

async fn graceful_shutdown<G: GearUnit>(
    unit: &G,
    fixture: &Fixture,
    running: &mut Running,
) -> Result<()> {
    until_resolvable(unit, fixture, running).await?;
    tokio::time::timeout(
        SHUTDOWN + Duration::from_secs(1),
        running.process(GEAR)?.finish(),
    )
    .await
    .context("the gear did not exit after SIGTERM")?
    .context("the gear did not shut down cleanly")?;
    let limit = Instant::now() + RECOVERY;
    loop {
        let resolved = resolve(unit, fixture, running).await?;
        if resolved.is_none() {
            break;
        }
        ensure!(
            Instant::now() < limit,
            "the stopped gear still resolves to {resolved:?} after {RECOVERY:?}"
        );
        sleep(RECHECK).await;
    }
    let directory = running.endpoint(FLIGHT_CONTROL, "grpc")?.to_owned();
    let listed =
        directory::instances(&directory, &fixture.platform_token, unit.gear_name()).await?;
    ensure!(
        listed.is_empty(),
        "the stopped gear is still listed: {listed:?}"
    );
    Ok(())
}

async fn survives_flight_control_restart<G: GearUnit>(
    unit: &G,
    fixture: &Fixture,
    running: &mut Running,
) -> Result<()> {
    let endpoint = until_resolvable(unit, fixture, running).await?;
    let consumer = unit.consumer(fixture, &endpoint).await?;
    until_accepted(unit, fixture, &consumer).await?;
    let gear = running.process(GEAR)?.pid();
    running.restart(FLIGHT_CONTROL).await?;
    // The restarted directory starts empty (service-discovery keeps no state),
    // so resolving the gear again proves it registered again.
    until_resolvable(unit, fixture, running).await?;
    let process = running.process(GEAR)?;
    process.require_owned()?;
    ensure!(
        process.pid() == gear,
        "the gear process changed during the Flight Control restart"
    );
    ensure!(
        process.find_event(REREGISTERED)?.is_some(),
        "the gear did not log its re-registration ({REREGISTERED:?})"
    );
    until_accepted(unit, fixture, &consumer).await?;
    require_ready(unit).await?;
    running.process(GEAR)?.require_owned()
}

/// Declares one `#[tokio::test]` per [`Scenario`] for the [`GearUnit`] that
/// `$unit` builds. `$unit` is evaluated once per test, inside a function that
/// returns `anyhow::Result<()>`, so it may use `?`.
///
/// ```ignore
/// oop_harness::oop_matrix!(EventBroker::new()?);
/// ```
#[macro_export]
macro_rules! oop_matrix {
    ($unit:expr) => {
        #[tokio::test]
        async fn ready_and_resolvable() -> anyhow::Result<()> {
            $crate::matrix::run($unit, $crate::matrix::Scenario::ReadyAndResolvable).await
        }

        #[tokio::test]
        async fn consumer_call() -> anyhow::Result<()> {
            $crate::matrix::run($unit, $crate::matrix::Scenario::ConsumerCall).await
        }

        #[tokio::test]
        async fn refuses_bad_credentials() -> anyhow::Result<()> {
            $crate::matrix::run($unit, $crate::matrix::Scenario::RefusesBadCredentials).await
        }

        #[tokio::test]
        async fn recovers_from_gear_restart() -> anyhow::Result<()> {
            $crate::matrix::run($unit, $crate::matrix::Scenario::RecoversFromGearRestart).await
        }

        #[tokio::test]
        async fn graceful_shutdown() -> anyhow::Result<()> {
            $crate::matrix::run($unit, $crate::matrix::Scenario::GracefulShutdown).await
        }

        #[tokio::test]
        async fn survives_flight_control_restart() -> anyhow::Result<()> {
            $crate::matrix::run(
                $unit,
                $crate::matrix::Scenario::SurvivesFlightControlRestart,
            )
            .await
        }
    };
}
