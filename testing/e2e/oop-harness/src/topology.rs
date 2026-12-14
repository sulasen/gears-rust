//! A topology of N executables: declared, started in dependency order, waited
//! on until ready, and torn down together.
//!
//! ```no_run
//! # async fn demo() -> anyhow::Result<()> {
//! use oop_harness::readiness::{self, AdmissionChecks};
//! use oop_harness::{NodeSpec, Readiness, Topology, binary};
//! use serde_json::json;
//!
//! let host = binary::validated_env_path("E2E_FLIGHT_CONTROL_BINARY")?;
//! let gear = binary::validated_env_path("E2E_BINARY")?;
//! let token = "per-run-platform-secret".to_owned();
//! let host_token = token.clone();
//! let mut running = Topology::new()?
//!     // Every node's log is screened for the platform token.
//!     .secrets([token.as_str()])
//!     .node(
//!         NodeSpec::new("host", host)
//!             .config(move |_ctx, dir| Ok(json!({"server": {"home_dir": dir}})))
//!             .args(["run"])
//!             .ready(Readiness::custom(move |process, _ctx| {
//!                 let token = host_token.clone();
//!                 Box::pin(async move {
//!                     let client = readiness::http_client()?;
//!                     let checks = AdmissionChecks {
//!                         label: "host",
//!                         registry_entities: &[],
//!                         grpc_services: &[],
//!                     };
//!                     let admitted =
//!                         readiness::flight_control_admitted(process, &client, &token, &checks)
//!                             .await?;
//!                     Ok([
//!                         ("grpc".to_owned(), admitted.grpc),
//!                         ("gateway".to_owned(), admitted.gateway.to_string()),
//!                     ]
//!                     .into())
//!                 })
//!             })),
//!     )
//!     .node(
//!         NodeSpec::new("gear", gear)
//!             .after(["host"])
//!             .env_from("TOOLKIT_DIRECTORY_ENDPOINT", |ctx| {
//!                 Ok(ctx.endpoint("host", "grpc")?.to_owned())
//!             })
//!             .config(|_ctx, dir| Ok(json!({"server": {"home_dir": dir}})))
//!             .args(["run"])
//!             .ready(Readiness::BoundHttp),
//!     )
//!     .start()
//!     .await?;
//! let base = running.endpoint("gear", "http")?.to_owned();
//! running.stop("gear")?;
//! # let _ = base;
//! # Ok(())
//! # }
//! ```

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::pin::Pin;
use std::process::Command;

use anyhow::{Context as _, Result, bail, ensure};
use serde_json::Value;
use tokio::time::timeout;

use crate::failure::render_logs;
use crate::home::{Home, write_config};
use crate::poll::{self, STARTUP};
use crate::process::{Process, ProcessOptions, clean_command};

/// An argument equal to this is replaced by the config path instead of the
/// `--config <path>` pair being prepended, for binaries that take the path at
/// another position.
pub const CONFIG_PLACEHOLDER: &str = "{config}";

fn failure_log(process: &Process) -> String {
    process
        .safe_log()
        .unwrap_or_else(|error| format!("log withheld: {error}"))
}

/// Named endpoints a node published once it was ready (for example `http`).
pub type Endpoints = BTreeMap<String, String>;

type EnvFn = Box<dyn Fn(&Context) -> Result<String>>;
type ConfigFn = Box<dyn Fn(&Context, &Path) -> Result<Value>>;
type ReadyFuture<'a> = Pin<Box<dyn Future<Output = Result<Endpoints>> + 'a>>;
type ReadyFn = Box<dyn for<'a> Fn(&'a mut Process, &'a Context) -> ReadyFuture<'a>>;

/// What a node is observed doing before the next nodes start.
pub enum Readiness {
    /// The process is alive and owned (no readiness signal exists). Checked once,
    /// right after the spawn: a later crash is not noticed.
    Live,
    /// The process logged a structured event with this `fields.message`.
    LogEvent(String),
    /// The toolkit logged its bound HTTP listener; publishes it as `http`.
    BoundHttp,
    /// A custom probe; the endpoints it returns are published to later nodes.
    Custom(ReadyFn),
}

impl Readiness {
    /// Wraps a custom probe. Write the closure as
    /// `|process, ctx| Box::pin(async move { ... })`.
    pub fn custom<F>(probe: F) -> Self
    where
        F: for<'a> Fn(&'a mut Process, &'a Context) -> ReadyFuture<'a> + 'static,
    {
        Self::Custom(Box::new(probe))
    }

    async fn wait(&self, process: &mut Process, ctx: &Context) -> Result<Endpoints> {
        match self {
            Self::Live => {
                process.require_owned()?;
                Ok(Endpoints::new())
            }
            Self::LogEvent(message) => {
                poll::until(&format!("log event {message:?}"), STARTUP, || {
                    let found = process
                        .require_live()
                        .and_then(|()| process.find_event(message));
                    std::future::ready(found.map(|event| event.map(|_| ())))
                })
                .await?;
                Ok(Endpoints::new())
            }
            Self::BoundHttp => {
                let addr = poll::until("bound HTTP listener", STARTUP, || {
                    let bound = process.require_live().and_then(|()| process.bound_http());
                    std::future::ready(bound)
                })
                .await?;
                Ok(Endpoints::from([(
                    "http".to_owned(),
                    format!("http://{addr}"),
                )]))
            }
            Self::Custom(probe) => probe(process, ctx).await,
        }
    }
}

/// Declaration of one process of a topology.
pub struct NodeSpec {
    name: String,
    binary: PathBuf,
    args: Vec<String>,
    env: Vec<(String, String)>,
    env_from: Vec<(String, EnvFn)>,
    after: Vec<String>,
    options: ProcessOptions,
    config: Option<ConfigFn>,
    config_flag: Option<String>,
    readiness: Readiness,
}

impl NodeSpec {
    /// A node named `name` running `binary` (select it with
    /// [`crate::binary`]).
    #[must_use]
    pub fn new(name: &str, binary: impl Into<PathBuf>) -> Self {
        Self {
            name: name.to_owned(),
            binary: binary.into(),
            args: Vec::new(),
            env: Vec::new(),
            env_from: Vec::new(),
            after: Vec::new(),
            options: ProcessOptions::default(),
            config: None,
            config_flag: None,
            readiness: Readiness::Live,
        }
    }

    /// Arguments placed after the `--config <path>` pair (or with the config
    /// path substituted for [`CONFIG_PLACEHOLDER`]).
    #[must_use]
    pub fn args<I, S>(mut self, args: I) -> Self
    where
        I: IntoIterator<Item = S>,
        S: Into<String>,
    {
        self.args.extend(args.into_iter().map(Into::into));
        self
    }

    /// Sets an environment variable (the environment is otherwise cleared).
    #[must_use]
    pub fn env(mut self, key: &str, value: &str) -> Self {
        self.env.push((key.to_owned(), value.to_owned()));
        self
    }

    /// Sets an environment variable computed from the endpoints of the nodes
    /// started before this one (for example `TOOLKIT_DIRECTORY_ENDPOINT`).
    #[must_use]
    pub fn env_from(
        mut self,
        key: &str,
        value: impl Fn(&Context) -> Result<String> + 'static,
    ) -> Self {
        self.env_from.push((key.to_owned(), Box::new(value)));
        self
    }

    /// Nodes that must be ready before this one starts.
    #[must_use]
    pub fn after<I, S>(mut self, nodes: I) -> Self
    where
        I: IntoIterator<Item = S>,
        S: Into<String>,
    {
        self.after.extend(nodes.into_iter().map(Into::into));
        self
    }

    /// Settings for the process wrapper (failure role, secrets to keep out of
    /// the log).
    #[must_use]
    pub fn options(mut self, options: ProcessOptions) -> Self {
        self.options = options;
        self
    }

    /// Builds the node's config from the endpoints of the nodes it comes
    /// after and its own directory. It is written as `<dir>/config.yaml` and
    /// passed with `--config`.
    #[must_use]
    pub fn config(mut self, build: impl Fn(&Context, &Path) -> Result<Value> + 'static) -> Self {
        self.config = Some(Box::new(build));
        self
    }

    /// Replaces the flag that carries the config path (default `--config`).
    #[must_use]
    pub fn config_flag(mut self, flag: &str) -> Self {
        self.config_flag = Some(flag.to_owned());
        self
    }

    /// What to wait for before the node counts as ready.
    #[must_use]
    pub fn ready(mut self, readiness: Readiness) -> Self {
        self.readiness = readiness;
        self
    }
}

/// What a node's config and probes can read about the nodes started before it.
#[derive(Debug, Default)]
pub struct Context {
    dirs: BTreeMap<String, PathBuf>,
    endpoints: BTreeMap<String, Endpoints>,
}

impl Context {
    /// The working directory of `node`.
    pub fn dir(&self, node: &str) -> Result<&Path> {
        self.dirs
            .get(node)
            .map(PathBuf::as_path)
            .with_context(|| format!("node {node} has not started"))
    }

    /// The endpoint `key` published by `node`.
    pub fn endpoint(&self, node: &str, key: &str) -> Result<&str> {
        self.endpoints
            .get(node)
            .and_then(|published| published.get(key))
            .map(String::as_str)
            .with_context(|| format!("node {node} published no endpoint {key}"))
    }
}

/// Builder of a topology.
pub struct Topology {
    home: Home,
    nodes: Vec<NodeSpec>,
    secrets: Vec<String>,
}

impl Topology {
    /// An empty topology with its own temporary home.
    pub fn new() -> Result<Self> {
        Ok(Self {
            home: Home::new()?,
            nodes: Vec::new(),
            secrets: Vec::new(),
        })
    }

    /// Values that must never appear in the output of any node of this
    /// topology (tokens, passwords). Every node screens its log against them,
    /// in addition to its own [`ProcessOptions`] secrets.
    #[must_use]
    pub fn secrets<I, S>(mut self, secrets: I) -> Self
    where
        I: IntoIterator<Item = S>,
        S: Into<String>,
    {
        // An empty secret would match every log, so it is ignored.
        self.secrets.extend(
            secrets
                .into_iter()
                .map(Into::into)
                .filter(|s: &String| !s.is_empty()),
        );
        self
    }

    /// Declares a node.
    #[must_use]
    pub fn node(mut self, spec: NodeSpec) -> Self {
        self.nodes.push(spec);
        self
    }

    /// Starts the nodes in dependency order, waiting for each to be ready.
    ///
    /// A node that fails to become ready fails the start with its captured
    /// log in the error.
    pub async fn start(self) -> Result<Running> {
        let order = start_order(&self.nodes)?;
        for node in &self.nodes {
            node.validate()?;
        }
        let mut running = Running {
            ctx: Context::default(),
            procs: BTreeMap::new(),
            retired: Vec::new(),
            restarts: BTreeMap::new(),
            specs: BTreeMap::new(),
            order: Vec::new(),
            secrets: self.secrets,
            home: self.home,
        };
        let mut nodes: BTreeMap<String, NodeSpec> = self
            .nodes
            .into_iter()
            .map(|node| (node.name.clone(), node))
            .collect();
        for name in order {
            let spec = nodes.remove(&name).context("node declared twice")?;
            let dir = running.home.create_dir(&name)?;
            running.ctx.dirs.insert(name.clone(), dir.clone());
            let config = match &spec.config {
                Some(build) => Some(write_config(
                    &dir,
                    "config.yaml",
                    &build(&running.ctx, &dir)?,
                )?),
                None => None,
            };
            running.order.push(name.clone());
            running.specs.insert(name.clone(), (spec, config));
            if let Err(error) = running.launch(&name, &name).await {
                // The nodes started before the failing one, for the report.
                let earlier = running.logs();
                return Err(if earlier.is_empty() {
                    error
                } else {
                    error.context(format!(
                        "logs of the nodes started before {name}:\n{earlier}"
                    ))
                });
            }
        }
        Ok(running)
    }
}

impl NodeSpec {
    fn validate(&self) -> Result<()> {
        if self.args.iter().any(|arg| arg == CONFIG_PLACEHOLDER) {
            ensure!(
                self.config.is_some(),
                "node {} uses {CONFIG_PLACEHOLDER} in its args but has no config builder",
                self.name
            );
            ensure!(
                self.config_flag.is_none(),
                "node {} combines {CONFIG_PLACEHOLDER} with a config flag; the flag would be ignored",
                self.name
            );
        }
        Ok(())
    }
}

/// Declaration order, with each node after everything it depends on.
fn start_order(nodes: &[NodeSpec]) -> Result<Vec<String>> {
    let mut names = Vec::new();
    for node in nodes {
        ensure!(
            !names.contains(&node.name),
            "node {} declared twice",
            node.name
        );
        names.push(node.name.clone());
    }
    let mut order: Vec<String> = Vec::new();
    while order.len() < nodes.len() {
        let before = order.len();
        for node in nodes {
            if order.contains(&node.name) {
                continue;
            }
            for dependency in &node.after {
                ensure!(
                    names.contains(dependency),
                    "node {} comes after unknown node {dependency}",
                    node.name
                );
            }
            if node
                .after
                .iter()
                .all(|dependency| order.contains(dependency))
            {
                order.push(node.name.clone());
            }
        }
        if order.len() == before {
            bail!("topology has a dependency cycle");
        }
    }
    Ok(order)
}

/// A started topology. Dropping it stops every process.
pub struct Running {
    ctx: Context,
    procs: BTreeMap<String, Process>,
    // Processes replaced by `restart`, kept so their logs stay in the report
    // and in the secret screening.
    retired: Vec<(String, Process)>,
    restarts: BTreeMap<String, u32>,
    specs: BTreeMap<String, (NodeSpec, Option<PathBuf>)>,
    order: Vec<String>,
    secrets: Vec<String>,
    // Declared last so the processes are gone before their directory.
    home: Home,
}

#[allow(unknown_lints, de1301_no_print_macros)] // teardown errors go to the test runner's captured stderr
impl Drop for Running {
    fn drop(&mut self) {
        if let Err(error) = self.shutdown() {
            eprintln!("Topology teardown failed: {error}");
        }
    }
}

impl Running {
    async fn launch(&mut self, name: &str, log_name: &str) -> Result<()> {
        let (spec, config) = self.specs.get(name).context("unknown node")?;
        let dir = self.ctx.dir(name)?.to_path_buf();
        let mut cmd: Command = clean_command(&spec.binary);
        let placeholder = spec.args.iter().any(|arg| arg == CONFIG_PLACEHOLDER);
        if let (Some(config), false) = (config, placeholder) {
            cmd.arg(spec.config_flag.as_deref().unwrap_or("--config"))
                .arg(config);
        }
        for arg in &spec.args {
            match config {
                Some(config) if arg == CONFIG_PLACEHOLDER => cmd.arg(config),
                _ => cmd.arg(arg),
            };
        }
        for (key, value) in &spec.env {
            cmd.env(key, value);
        }
        for (key, value) in &spec.env_from {
            cmd.env(key, value(&self.ctx)?);
        }
        let mut process = Process::spawn(
            cmd,
            &dir,
            log_name,
            spec.options.with_extra_secrets(&self.secrets),
        )?;
        let ready = timeout(STARTUP, spec.readiness.wait(&mut process, &self.ctx)).await;
        let endpoints = match ready {
            Ok(Ok(endpoints)) => endpoints,
            Ok(Err(error)) => {
                let log = failure_log(&process);
                return Err(error.context(format!("{name} failed before ready:\n{log}")));
            }
            Err(_) => {
                let log = failure_log(&process);
                bail!("{name} not ready within {STARTUP:?}:\n{log}");
            }
        };
        self.ctx.endpoints.insert(name.to_owned(), endpoints);
        self.procs.insert(name.to_owned(), process);
        Ok(())
    }

    /// The process of `node`.
    pub fn process(&mut self, node: &str) -> Result<&mut Process> {
        self.procs
            .get_mut(node)
            .with_context(|| format!("node {node} is not running"))
    }

    /// The endpoint `key` published by `node`.
    pub fn endpoint(&self, node: &str, key: &str) -> Result<&str> {
        self.ctx.endpoint(node, key)
    }

    /// The working directory shared by the whole topology.
    #[must_use]
    pub fn home(&self) -> &Home {
        &self.home
    }

    /// Kills `node` and waits for it. Its log stays readable.
    pub fn stop(&mut self, node: &str) -> Result<()> {
        self.process(node)?.stop()
    }

    /// Stops `node` if needed and starts it again with the same command and
    /// config, waiting for readiness. The new log is `<node>-<n>.log`.
    ///
    /// Fails if the node publishes different endpoints than before, so a
    /// node whose address is ephemeral cannot be restarted this way; pin its
    /// address in the config.
    pub async fn restart(&mut self, node: &str) -> Result<()> {
        self.stop(node)?;
        let count = self.restarts.entry(node.to_owned()).or_default();
        *count += 1;
        let log_name = format!("{node}-{count}");
        if let Some(old) = self.procs.remove(node) {
            let label = if *count == 1 {
                node.to_owned()
            } else {
                format!("{node}-{}", *count - 1)
            };
            self.retired.push((label, old));
        }
        // Cleared first so a failed relaunch leaves no stale endpoints behind.
        let before = self.ctx.endpoints.remove(node);
        self.launch(node, &log_name).await?;
        let after = self.ctx.endpoints.get(node).cloned();
        ensure!(
            before == after,
            "restarted node {node} published different endpoints: before {before:?}, after {after:?}"
        );
        Ok(())
    }

    /// Every node's log as one failure report: the processes `restart`
    /// replaced first (oldest first, labelled `<node>` then `<node>-<n>`),
    /// then the current ones in start order.
    #[must_use]
    pub fn logs(&self) -> String {
        let current = self.order.iter().filter_map(|name| {
            self.procs.get(name).map(|process| {
                let label = match self.restarts.get(name) {
                    Some(count) => format!("{name}-{count}"),
                    None => name.clone(),
                };
                (label, process)
            })
        });
        let all: Vec<(String, &Process)> = self
            .retired
            .iter()
            .map(|(label, process)| (label.clone(), process))
            .chain(current)
            .collect();
        render_logs(
            all.iter()
                .map(|(label, process)| (label.as_str(), process.safe_log())),
        )
    }

    /// Fails when any process of the topology, a replaced one included, wrote
    /// a registered secret to its log.
    pub fn screen_logs(&self) -> Result<()> {
        for (label, process) in self
            .retired
            .iter()
            .map(|(label, process)| (label.as_str(), process))
            .chain(
                self.procs
                    .iter()
                    .map(|(name, process)| (name.as_str(), process)),
            )
        {
            process.safe_log().with_context(|| format!("{label} log"))?;
        }
        Ok(())
    }

    /// Stops every node in reverse start order.
    pub fn shutdown(&mut self) -> Result<()> {
        for name in self.order.iter().rev() {
            if let Some(process) = self.procs.get_mut(name) {
                process.stop()?;
            }
        }
        Ok(())
    }
}

#[cfg(all(test, unix))]
mod tests {
    use serde_json::json;

    use super::{NodeSpec, Readiness, Topology};
    use crate::process::ProcessOptions;

    const SERVE: &str = r#"echo '{"fields":{"message":"ready","addr":"127.0.0.1:1"}}'; while :; do sleep 0.1; done"#;

    fn sh(name: &str, script: &str) -> NodeSpec {
        NodeSpec::new(name, "/bin/sh").args(["-c", script])
    }

    #[tokio::test]
    async fn starts_in_dependency_order_and_publishes_endpoints() {
        let mut running = Topology::new()
            .unwrap()
            .node(
                NodeSpec::new("gear", "/bin/sh")
                    .args([
                        "-c",
                        "echo '{\"fields\":{\"message\":\"ready\"}}'; while :; do sleep 0.1; done",
                        "{config}",
                    ])
                    .after(["host"])
                    .config(|ctx, _| Ok(json!({"host": ctx.endpoint("host", "x")?})))
                    .ready(Readiness::LogEvent("ready".into())),
            )
            .node(sh("host", SERVE).ready(Readiness::custom(|process, _| {
                Box::pin(async move {
                    process.require_owned()?;
                    Ok([("x".to_owned(), "http://127.0.0.1:1".to_owned())].into())
                })
            })))
            .start()
            .await
            .unwrap();
        assert_eq!(running.endpoint("host", "x").unwrap(), "http://127.0.0.1:1");
        let gear_dir = running.home().path().join("gear");
        let config = std::fs::read_to_string(gear_dir.join("config.yaml")).unwrap();
        assert!(config.contains("http://127.0.0.1:1"));
        let before = running.process("gear").unwrap().pid();
        running.restart("gear").await.unwrap();
        assert_ne!(running.process("gear").unwrap().pid(), before);
        let report = running.logs();
        assert!(report.contains("gear log:"), "{report}");
        assert!(report.contains("gear-1 log:"), "{report}");
        running.screen_logs().unwrap();
        running.shutdown().unwrap();
    }

    #[tokio::test]
    async fn env_from_reads_published_endpoints() {
        let mut running = Topology::new()
            .unwrap()
            .node(sh("host", SERVE).ready(Readiness::custom(|_, _| {
                Box::pin(async {
                    Ok([("grpc".to_owned(), "http://127.0.0.1:7".to_owned())].into())
                })
            })))
            .node(
                sh(
                    "gear",
                    r#"echo "{\"fields\":{\"message\":\"$DIR\"}}"; while :; do sleep 0.1; done"#,
                )
                .after(["host"])
                .env_from("DIR", |ctx| Ok(ctx.endpoint("host", "grpc")?.to_owned()))
                .ready(Readiness::LogEvent("http://127.0.0.1:7".into())),
            )
            .start()
            .await
            .unwrap();
        running.shutdown().unwrap();
    }

    #[tokio::test]
    async fn a_secret_in_a_replaced_process_log_fails_the_screening() {
        // Only the first run prints the secret: the marker file in the node's
        // directory exists after it.
        let script = r#"m="$(dirname "$1")/seen"; if [ ! -e "$m" ]; then touch "$m"; echo hush-marker; fi; echo up; while :; do sleep 0.1; done"#;
        let mut running = Topology::new()
            .unwrap()
            .secrets(["hush-marker"])
            .node(
                NodeSpec::new("gear", "/bin/sh")
                    .args(["-c", script, "sh", "{config}"])
                    .config(|_, _| Ok(json!({})))
                    // Reads the raw log: the screened accessors refuse it.
                    .ready(Readiness::custom(|process, _| {
                        Box::pin(async move {
                            let log = process.log_path().to_path_buf();
                            crate::poll::until("up", crate::poll::STARTUP, || {
                                let up = std::fs::read_to_string(&log)
                                    .is_ok_and(|text| text.contains("up"));
                                std::future::ready(Ok(up.then_some(())))
                            })
                            .await?;
                            Ok(super::Endpoints::new())
                        })
                    })),
            )
            .start()
            .await
            .unwrap();
        running.restart("gear").await.unwrap();
        let error = running.screen_logs().unwrap_err();
        assert_eq!(error.to_string(), "gear log", "{error:#}");
        assert!(running.logs().contains("gear log withheld"));
        running.shutdown().unwrap();
    }

    #[tokio::test]
    async fn a_crashing_node_fails_start_with_its_log() {
        let error = Topology::new()
            .unwrap()
            .node(sh("bad", "echo boom-marker; exit 3").ready(Readiness::LogEvent("never".into())))
            .start()
            .await
            .err()
            .unwrap();
        assert!(format!("{error:#}").contains("boom-marker"), "{error:#}");
    }

    #[tokio::test]
    async fn a_secret_in_the_log_withholds_it() {
        let error = Topology::new()
            .unwrap()
            .node(
                sh("leaky", "echo s3cr3t-value; exit 0")
                    .options(ProcessOptions::default().secrets(["s3cr3t-value"]))
                    .ready(Readiness::LogEvent("never".into())),
            )
            .start()
            .await
            .err()
            .unwrap();
        let text = format!("{error:#}");
        assert!(text.contains("credential appeared"), "{text}");
        assert!(!text.contains("s3cr3t-value"), "{text}");
    }

    #[tokio::test]
    async fn empty_secrets_are_ignored() {
        let mut running = Topology::new()
            .unwrap()
            .secrets([""])
            .node(
                sh("n", SERVE)
                    .options(ProcessOptions::default().secrets([""]))
                    .ready(Readiness::LogEvent("ready".into())),
            )
            .start()
            .await
            .unwrap();
        running.shutdown().unwrap();
    }

    #[tokio::test]
    async fn topology_wide_secrets_screen_every_node() {
        let error = Topology::new()
            .unwrap()
            .secrets(["wide-secret"])
            .node(
                sh("leaky", "echo wide-secret; exit 0").ready(Readiness::LogEvent("never".into())),
            )
            .start()
            .await
            .err()
            .unwrap();
        let text = format!("{error:#}");
        assert!(text.contains("credential appeared"), "{text}");
        assert!(!text.contains("wide-secret"), "{text}");
    }

    #[tokio::test]
    async fn bound_http_publishes_the_listener_and_live_needs_no_signal() {
        let serve = r#"echo '{"fields":{"message":"OoP HTTP server bound (probes live; gear routes attach after start)","addr":"127.0.0.1:4242"}}'; while :; do sleep 0.1; done"#;
        let mut running = Topology::new()
            .unwrap()
            .node(sh("http", serve).ready(Readiness::BoundHttp))
            .node(sh("live", "while :; do sleep 0.1; done").ready(Readiness::Live))
            .start()
            .await
            .unwrap();
        assert_eq!(
            running.endpoint("http", "http").unwrap(),
            "http://127.0.0.1:4242"
        );
        assert!(running.endpoint("live", "http").is_err());
        running.shutdown().unwrap();
    }

    fn argv_probe() -> Readiness {
        Readiness::custom(|process, _| {
            Box::pin(async move {
                process.exited().await?;
                Ok([("argv".to_owned(), process.safe_log()?)].into())
            })
        })
    }

    #[tokio::test]
    async fn assembles_argv_config_pair_first_or_by_placeholder() {
        let running = Topology::new()
            .unwrap()
            .node(
                NodeSpec::new("pair", "/bin/echo")
                    .config(|_, _| Ok(json!({})))
                    .args(["run", "--x"])
                    .ready(argv_probe()),
            )
            .node(
                NodeSpec::new("placed", "/bin/echo")
                    .config(|_, _| Ok(json!({})))
                    .args(["run", "{config}", "--x"])
                    .ready(argv_probe()),
            )
            .start()
            .await
            .unwrap();
        let pair = running.endpoint("pair", "argv").unwrap();
        assert!(
            pair.starts_with("--config ") && pair.trim_end().ends_with("config.yaml run --x"),
            "{pair}"
        );
        let placed = running.endpoint("placed", "argv").unwrap();
        assert!(
            placed.starts_with("run ") && placed.trim_end().ends_with("config.yaml --x"),
            "{placed}"
        );
        assert!(!placed.contains("--config"), "{placed}");
    }

    #[tokio::test]
    async fn a_failed_relaunch_leaves_no_endpoints() {
        let counter = std::sync::Arc::new(std::sync::atomic::AtomicU32::new(0));
        let seen = counter.clone();
        let mut running = Topology::new()
            .unwrap()
            .node(sh("n", SERVE).ready(Readiness::custom(move |_, _| {
                let n = seen.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
                Box::pin(async move {
                    anyhow::ensure!(n == 0, "second start refused");
                    Ok([("x".to_owned(), "v".to_owned())].into())
                })
            })))
            .start()
            .await
            .unwrap();
        assert!(running.restart("n").await.is_err());
        assert!(running.endpoint("n", "x").is_err());
    }

    #[tokio::test]
    async fn restart_rejects_changed_endpoints_and_clears_them_on_failure() {
        let counter = std::sync::Arc::new(std::sync::atomic::AtomicU32::new(0));
        let seen = counter.clone();
        let mut running = Topology::new()
            .unwrap()
            .node(sh("n", SERVE).ready(Readiness::custom(move |_, _| {
                let n = seen.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
                Box::pin(async move { Ok([("x".to_owned(), format!("v{n}"))].into()) })
            })))
            .start()
            .await
            .unwrap();
        let error = running.restart("n").await.unwrap_err();
        assert!(
            format!("{error:#}").contains("different endpoints"),
            "{error:#}"
        );
    }

    #[test]
    fn rejects_a_placeholder_without_config_or_with_a_flag() {
        let no_config = sh("a", "").args(["{config}"]).validate();
        assert!(format!("{:#}", no_config.unwrap_err()).contains("no config builder"));
        let flagged = sh("b", "")
            .args(["{config}"])
            .config(|_, _| Ok(json!({})))
            .config_flag("--cfg")
            .validate();
        assert!(format!("{:#}", flagged.unwrap_err()).contains("config flag"));
    }

    #[test]
    fn rejects_cycles_and_unknown_dependencies() {
        let cycle = super::start_order(&[sh("a", "").after(["b"]), sh("b", "").after(["a"])]);
        assert!(format!("{:#}", cycle.unwrap_err()).contains("dependency cycle"));
        let unknown = super::start_order(&[sh("a", "").after(["zzz"])]);
        assert!(format!("{:#}", unknown.unwrap_err()).contains("unknown node zzz"));
    }
}
