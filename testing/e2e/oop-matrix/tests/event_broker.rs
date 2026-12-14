//! The Event Broker unit (`cf-gears-event-broker-server`, standalone mode,
//! memory backend, `SQLite` metadata) in the scenario matrix.
//!
//! Tenant plane: a consumer lists consumer groups through the broker's REST
//! SDK client (`RestBroker`) with the fixture tenant bearer. The broker
//! validates the bearer through Flight Control's bearer-validation bridge
//! (`--e2e-flight-control`) and asks Flight Control's `AuthZ` resolver for the
//! decision, so a served call crosses both process boundaries.

use std::net::SocketAddr;

use anyhow::Result;
use event_broker_sdk::api::EventBrokerApi as _;
use event_broker_sdk::models::ConsumerGroupQuery;
use event_broker_sdk::rest::RestBroker;
use oop_harness::directory::INTERNAL_TOKEN_HEADER;
use oop_harness::flight_control::{NODE as FLIGHT_CONTROL, OWNER_SUBJECT, OWNER_TENANT};
use oop_harness::matrix::{
    Credential, DRAIN_TIMEOUT_SECS, Fixture, GEAR, GearUnit, Locator, Outcome,
};
use oop_harness::{NodeSpec, binary, ports, readiness};
use serde_json::json;
use toolkit_security::SecurityContext;

const TOPIC: &str = "gts.cf.core.events.topic.v1~";
const GROUPS: &str = "/event-broker/v1/consumer-groups";

struct EventBroker {
    http: SocketAddr,
}

impl EventBroker {
    fn new() -> Result<Self> {
        Ok(Self {
            http: ports::free_loopback_addr()?,
        })
    }
}

struct Consumer {
    broker: RestBroker,
    raw: reqwest::Client,
    base: String,
}

impl GearUnit for EventBroker {
    type Consumer = Consumer;

    fn node(&self, fixture: &Fixture) -> Result<NodeSpec> {
        let binary = binary::validated_env_path("E2E_EVENT_BROKER_BINARY")?;
        let auth = fixture.platform_auth();
        let listen = self.http.to_string();
        let base = self.readyz_base();
        Ok(NodeSpec::new(GEAR, binary)
            .env_from("E2E_FLIGHT_CONTROL_ENDPOINT", |ctx| {
                Ok(ctx.endpoint(FLIGHT_CONTROL, "grpc")?.to_owned())
            })
            .config(move |ctx, dir| {
                let gateway = ctx.endpoint(FLIGHT_CONTROL, "gateway")?;
                Ok(json!({
                    "server": {"home_dir": dir},
                    "logging": {"default": {"console_level": "info", "console_format": "json"}},
                    "database": {"servers": {"sqlite": {"engine": "sqlite"}}},
                    "oop_http": {
                        "listen_addr": listen, "advertise_uri": base,
                        "allow_loopback_advertise": true, "auth_disabled": false,
                        "internal_auth": auth, "drain_timeout_secs": DRAIN_TIMEOUT_SECS,
                    },
                    "gears": {"event-broker": {
                        "database": {"server": "sqlite", "file": "event_broker.db"},
                        "clients": {"consumes": {
                            "types-registry": {"endpoint": gateway},
                            "authz-resolver": {"endpoint": gateway},
                        }},
                        "config": {
                            "mode": "standalone",
                            "process": {"cluster": {"mode": "memory"}},
                            "backends": {"main": {"type": "gts.cf.core.events.backend.v1~cf.core.backend.memory.v1~"}},
                            "backend_routing": {(TOPIC): "main"},
                            "topics": {(TOPIC): {}},
                        },
                    }},
                }))
            })
            .args(["--e2e-flight-control", "run"]))
    }

    fn readyz_base(&self) -> String {
        format!("http://{}", self.http)
    }

    fn gear_name(&self) -> &'static str {
        "event-broker"
    }

    fn locator(&self) -> Locator {
        Locator::Rest {
            gear: self.gear_name().to_owned(),
        }
    }

    fn advertised(&self) -> String {
        self.readyz_base()
    }

    /// The broker's listener serves tenant routes only (no platform-plane
    /// route exists on it), so a wrong platform token can only be refused for
    /// its missing bearer, which `Missing` already shows.
    fn refusals(&self) -> &'static [Credential] {
        &[Credential::Missing, Credential::OtherPlane]
    }

    async fn consumer(&self, _fixture: &Fixture, endpoint: &str) -> Result<Consumer> {
        Ok(Consumer {
            broker: RestBroker::new(endpoint)?,
            raw: readiness::http_client()?,
            base: endpoint.trim_end_matches('/').to_owned(),
        })
    }

    async fn call(
        &self,
        fixture: &Fixture,
        consumer: &Consumer,
        credential: Credential,
    ) -> Result<Outcome> {
        let url = format!("{}{GROUPS}", consumer.base);
        let request = match credential {
            Credential::Valid => {
                let ctx = SecurityContext::builder()
                    .subject_id(OWNER_SUBJECT)
                    .subject_tenant_id(OWNER_TENANT)
                    .subject_type("user")
                    .bearer_token(fixture.owner_token.clone())
                    .build()?;
                return Ok(
                    match consumer
                        .broker
                        .list_consumer_groups(&ctx, ConsumerGroupQuery::default())
                        .await
                    {
                        Ok(_) => Outcome::Accepted,
                        Err(error) => Outcome::Failed(error.to_string()),
                    },
                );
            }
            Credential::Missing => consumer.raw.get(&url),
            Credential::WrongPlatform => consumer
                .raw
                .get(&url)
                .header(INTERNAL_TOKEN_HEADER, &fixture.wrong_platform_token),
            Credential::OtherPlane => consumer
                .raw
                .get(&url)
                .header(INTERNAL_TOKEN_HEADER, &fixture.platform_token),
        };
        Ok(Outcome::from_http(request.send().await?.status()))
    }
}

oop_harness::oop_matrix!(EventBroker::new()?);
