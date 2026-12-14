//! The cluster unit (`cluster-oop`, one standalone profile) in the scenario
//! matrix.
//!
//! Platform plane only: every method of the cluster contract takes a
//! `PlatformSecurityContext`. A consumer writes and reads a cache entry through
//! cluster-sdk's `RemoteClusterClient` (the client a deployed consumer gets)
//! with the platform token, at the gRPC endpoint the directory resolved. The
//! refusal probes call the generated `ClusterProfileApi` stub directly, so the
//! credential each one carries is exactly the one under test.

use std::net::SocketAddr;

use anyhow::Result;
use cluster_sdk::cache::{PutRequest, Ttl};
use cluster_sdk::grpc::stubs::profile::{
    DescribeProfilesRequest, cluster_profile_api_client::ClusterProfileApiClient,
};
use cluster_sdk::{ClusterClient as _, RemoteClusterClient};
use oop_harness::directory::INTERNAL_TOKEN_HEADER;
use oop_harness::matrix::{
    Credential, DRAIN_TIMEOUT_SECS, Fixture, GEAR, GearUnit, Locator, Outcome,
};
use oop_harness::{NodeSpec, binary, ports};
use serde_json::json;
use tonic::transport::Channel;
use toolkit_contract::runtime::config::InternalTokenProvider;

const PROFILE: &str = "orders";
const SERVICE: &str = "cluster.profile.v1.ClusterProfileApi";
const KEY: &str = "oop-matrix-probe";

struct Cluster {
    http: SocketAddr,
    grpc: SocketAddr,
}

impl Cluster {
    fn new() -> Result<Self> {
        Ok(Self {
            http: ports::free_loopback_addr()?,
            grpc: ports::free_loopback_addr()?,
        })
    }
}

struct Consumer {
    client: RemoteClusterClient,
    channel: Channel,
}

impl GearUnit for Cluster {
    type Consumer = Consumer;

    fn node(&self, fixture: &Fixture) -> Result<NodeSpec> {
        let binary = binary::validated_env_path("E2E_CLUSTER_BINARY")?;
        let auth = fixture.platform_auth();
        let http = self.http.to_string();
        let grpc = self.grpc.to_string();
        Ok(NodeSpec::new(GEAR, binary).config(move |_ctx, dir| {
            Ok(json!({
                "server": {"home_dir": dir},
                "logging": {"default": {"console_level": "info", "console_format": "json"}},
                "oop_http": {
                    "listen_addr": http, "allow_loopback_advertise": true,
                    "internal_auth": auth, "drain_timeout_secs": DRAIN_TIMEOUT_SECS,
                },
                "gears": {
                    "grpc-hub": {"config": {
                        "listen_addr": grpc, "internal_auth": auth,
                        "internal_auth_enforcement": "required",
                    }},
                    "cluster": {"config": {"profiles": {(PROFILE): {"cache": {"provider": "standalone"}}}}},
                },
            }))
        }))
    }

    fn readyz_base(&self) -> String {
        format!("http://{}", self.http)
    }

    fn gear_name(&self) -> &'static str {
        "cluster"
    }

    fn locator(&self) -> Locator {
        Locator::Grpc {
            service: SERVICE.to_owned(),
        }
    }

    fn advertised(&self) -> String {
        format!("http://{}", self.grpc)
    }

    async fn consumer(&self, fixture: &Fixture, endpoint: &str) -> Result<Consumer> {
        let token = InternalTokenProvider::from_token(fixture.platform_token.clone().into());
        Ok(Consumer {
            client: RemoteClusterClient::connect_lazy(endpoint, Some(&token))?,
            channel: tonic::transport::Endpoint::from_shared(endpoint.to_owned())?
                .connect_timeout(oop_harness::poll::CALL)
                .timeout(oop_harness::poll::CALL)
                .connect_lazy(),
        })
    }

    async fn call(
        &self,
        fixture: &Fixture,
        consumer: &Consumer,
        credential: Credential,
    ) -> Result<Outcome> {
        let token = match credential {
            Credential::Valid => return Ok(round_trip(&consumer.client).await),
            Credential::Missing => None,
            Credential::WrongPlatform => {
                Some((INTERNAL_TOKEN_HEADER, fixture.wrong_platform_token.clone()))
            }
            Credential::OtherPlane => {
                Some(("authorization", format!("Bearer {}", fixture.owner_token)))
            }
        };
        let mut request = tonic::Request::new(DescribeProfilesRequest {
            profiles: vec![PROFILE.to_owned()],
        });
        if let Some((header, value)) = token {
            request.metadata_mut().insert(header, value.parse()?);
        }
        let answer = ClusterProfileApiClient::new(consumer.channel.clone())
            .describe_profiles(request)
            .await;
        Ok(Outcome::from_grpc(&answer))
    }
}

/// Writes a fresh value and reads it back through the remote client.
async fn round_trip(client: &RemoteClusterClient) -> Outcome {
    let attempt = async {
        let cache = client.cache_backend(PROFILE)?;
        let value = uuid::Uuid::new_v4().to_string();
        cache
            .put(PutRequest {
                key: KEY,
                value: value.as_bytes(),
                ttl: Ttl::Indefinite,
            })
            .await?;
        let read = cache.get(KEY).await?;
        Ok::<_, cluster_sdk::ClusterError>(
            read.map(|entry| entry.value) == Some(value.into_bytes()),
        )
    };
    match attempt.await {
        Ok(true) => Outcome::Accepted,
        Ok(false) => Outcome::Failed("the cache did not return the value just written".to_owned()),
        Err(error) => Outcome::Failed(error.to_string()),
    }
}

oop_harness::oop_matrix!(Cluster::new()?);
