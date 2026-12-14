//! The Flight Control host of a multi-process test: the configuration of the
//! `test-flight-control` executable built with its `event-broker` profile
//! (`testing/e2e/test-flight-control`), and a [`NodeSpec`] that starts it on
//! pinned loopback ports and waits until it has admitted its fixture plugins.
//!
//! That profile composes service-discovery (the directory), grpc-hub,
//! api-gateway, types-registry, authn-resolver with `static-authn-plugin` in
//! `static_tokens` mode, the `AuthZ` fixture hierarchy (tenant-resolver,
//! authz-resolver and their static plugins, the Event Broker test policy) and
//! the bearer-validation bridge a gear started with `--e2e-flight-control`
//! uses. Both planes are enforced: the platform plane with a per-run shared
//! secret, the tenant plane with the bearer tokens listed here.

use std::net::SocketAddr;
use std::path::{Path, PathBuf};

use anyhow::{Result, ensure};
use serde_json::{Value, json};
use uuid::Uuid;

use crate::readiness::{self, AdmissionChecks};
use crate::topology::{NodeSpec, Readiness};

/// The node name [`node`] declares.
pub const NODE: &str = "flight-control";
/// The peer name of the platform-plane credential; Flight Control trusts it
/// to register any gear.
pub const PLATFORM_PEER: &str = "e2e-platform";
/// Subject of the tenant fixture bearer.
pub const OWNER_SUBJECT: Uuid = uuid::uuid!("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
/// Home tenant of the tenant fixture bearer (`TA`, a child of the root `T0`).
pub const OWNER_TENANT: Uuid = uuid::uuid!("00000000-0000-0000-0000-000000000002");
/// The `AuthZ` policy plugin the host must have admitted.
pub const POLICY_PLUGIN: &str = "gts.cf.toolkit.plugins.plugin.v1~cf.core.authz_resolver.plugin.v1~cf.e2e.eb_test_policy.plugin.v1";
/// The `AuthN` plugin the host must have admitted.
pub const AUTHN_PLUGIN: &str = "gts.cf.toolkit.plugins.plugin.v1~cf.core.authn_resolver.plugin.v1~cf.builtin.static_authn_resolver.plugin.v1";
/// The bearer-validation service gears started with `--e2e-flight-control`
/// call.
pub const BEARER_VALIDATION_SERVICE: &str = "test_flight_control.v1.BearerValidation";

/// What every Flight Control start waits for.
pub const ADMISSION: AdmissionChecks<'static> = AdmissionChecks {
    label: "Flight Control",
    registry_entities: &[POLICY_PLUGIN, AUTHN_PLUGIN],
    grpc_services: &[BEARER_VALIDATION_SERVICE],
};

/// The platform-plane credential section (`internal_auth`) for a shared
/// `secret`, used by Flight Control and by every gear that calls it.
#[must_use]
pub fn platform_auth(secret: &str) -> Value {
    json!({"provider": "shared_secret", "secret": secret, "peer_name": PLATFORM_PEER})
}

/// Where the host listens.
#[derive(Debug, Clone, Copy)]
pub struct Listeners {
    /// The grpc-hub listener, which also serves the directory.
    pub grpc: SocketAddr,
    /// The api-gateway (REST host) listener.
    pub gateway: SocketAddr,
}

/// The host configuration.
///
/// `owner_token` is the tenant bearer that authenticates as
/// [`OWNER_SUBJECT`] in [`OWNER_TENANT`]. `lease_ttl`, when set, shortens the
/// directory lease (humantime, for example `"6s"`) so registrations are renewed
/// and recovered quickly.
#[must_use]
pub fn config(
    home: &Path,
    auth: &Value,
    listeners: Listeners,
    owner_token: &str,
    lease_ttl: Option<&str>,
) -> Value {
    let t0 = "00000000-0000-0000-0000-000000000001";
    let ta = OWNER_TENANT;
    let tb = "00000000-0000-0000-0000-000000000003";
    let tc = "00000000-0000-0000-0000-000000000004";
    let tx = "00000000-0000-0000-0000-000000000005";
    let mut discovery = json!({"trusted_registrars": [PLATFORM_PEER]});
    if let Some(ttl) = lease_ttl {
        discovery["lease"] = json!({"ttl": ttl, "grace": ttl});
    }
    json!({
        "server":{"home_dir":home},
        "logging":{"default":{"console_level":"debug","console_format":"json"}},
        "database":{"servers":{"sqlite":{"engine":"sqlite"}}},
        "gears":{
            "grpc-hub":{"config":{"listen_addr":listeners.grpc.to_string(),"internal_auth":auth,"internal_auth_enforcement":"required"}},
            "api-gateway":{"config":{"bind_addr":listeners.gateway.to_string(),"internal_auth":auth,"auth_disabled":false,"require_auth_by_default":true}},
            "service-discovery":{"config":discovery},
            "types-registry":{"database":{"server":"sqlite","file":"registry.db"},"config":{}},
            "authn-resolver":{"config":{"vendor":"constructorfabric"}},
            "static-authn-plugin":{"config":{"vendor":"constructorfabric","mode":"static_tokens","tokens":[
                {"token":owner_token,"identity":{"subject_id":OWNER_SUBJECT,"subject_tenant_id":ta,"subject_type":"user","token_scopes":[]}}
            ]}},
            "tenant-resolver":{"config":{"vendor":"fixture-tenants"}},
            "static-tr-plugin":{"config":{"vendor":"fixture-tenants","tenants":[{"id":t0,"name":"T0"},
                {"id":ta,"name":"TA","parent_id":t0},{"id":tb,"name":"TB","parent_id":t0},
                {"id":tc,"name":"TC","parent_id":ta},{"id":tx,"name":"TX","parent_id":ta,"self_managed":true}]}},
            "authz-resolver":{"config":{"vendor":"fixture-shipped"}},
            "tr-authz-plugin":{"config":{"vendor":"fixture-shipped","priority":1}},
            "eb-test-policy":{"config":{}},
            "test-flight-control-authn":{"config":{}}
        }
    })
}

/// A Flight Control node named [`NODE`] on fixed loopback `listeners`, so
/// [`crate::Running::restart`] brings it back on the same addresses.
///
/// It publishes `grpc` (`http://<grpc-hub>`, the directory endpoint) and
/// `gateway` (the REST host base URL) once [`ADMISSION`] holds. `overrides` is
/// a JSON merge patch applied to [`config`] (see [`merge_patch`]); pass
/// `Value::Null` for none.
#[must_use]
pub fn node(
    binary: PathBuf,
    platform_token: &str,
    owner_token: &str,
    listeners: Listeners,
    lease_ttl: Option<&str>,
    overrides: Value,
) -> NodeSpec {
    let auth = platform_auth(platform_token);
    let owner = owner_token.to_owned();
    let lease = lease_ttl.map(str::to_owned);
    let token = platform_token.to_owned();
    NodeSpec::new(NODE, binary)
        .config(move |_ctx, dir| {
            let mut config = config(dir, &auth, listeners, &owner, lease.as_deref());
            merge_patch(&mut config, &overrides);
            Ok(config)
        })
        .args(["run"])
        .ready(Readiness::custom(move |process, _ctx| {
            let token = token.clone();
            Box::pin(async move {
                let client = readiness::http_client()?;
                let admitted =
                    readiness::flight_control_admitted(process, &client, &token, &ADMISSION)
                        .await?;
                Ok([
                    ("grpc".to_owned(), admitted.grpc),
                    ("gateway".to_owned(), admitted.gateway.to_string()),
                ]
                .into())
            })
        }))
}

/// Pins fresh loopback listeners for a host that must survive a restart.
pub fn pinned_listeners() -> Result<Listeners> {
    Ok(Listeners {
        grpc: crate::ports::free_loopback_addr()?,
        gateway: crate::ports::free_loopback_addr()?,
    })
}

/// Applies a JSON merge patch (RFC 7396) to `target`: objects merge
/// recursively, `null` removes a key, anything else replaces.
pub fn merge_patch(target: &mut Value, patch: &Value) {
    let Value::Object(patch) = patch else {
        if !patch.is_null() {
            patch.clone_into(target);
        }
        return;
    };
    if !target.is_object() {
        *target = Value::Object(serde_json::Map::new());
    }
    if let Value::Object(target) = target {
        for (key, value) in patch {
            if value.is_null() {
                target.remove(key);
            } else {
                merge_patch(target.entry(key.clone()).or_insert(Value::Null), value);
            }
        }
    }
}

/// Rejects a unit's patch ([`merge_patch`]) that would weaken what the matrix
/// relies on: it must not touch the directory lease (the deregistration
/// bound is chosen against `lease_ttl`), and the static `AuthN` plugin must
/// stay in `static_tokens` mode (never accept every bearer).
pub fn check_overrides(overrides: &Value, lease_ttl: &str) -> Result<()> {
    ensure!(
        overrides
            .pointer("/gears/service-discovery/config/lease")
            .is_none(),
        "a unit may not patch the directory lease (gears.service-discovery.config.lease)"
    );
    let any = crate::ports::ephemeral();
    let mut patched = config(
        Path::new("/"),
        &Value::Null,
        Listeners {
            grpc: any,
            gateway: any,
        },
        "",
        Some(lease_ttl),
    );
    merge_patch(&mut patched, overrides);
    let authn = &patched["gears"]["static-authn-plugin"]["config"];
    ensure!(
        authn["mode"] == "static_tokens",
        "a unit may not switch static-authn-plugin out of static_tokens mode: {}",
        authn["mode"]
    );
    ensure!(
        patched.pointer("/gears/service-discovery/config/lease")
            == Some(&json!({"ttl": lease_ttl, "grace": lease_ttl})),
        "the directory lease changed under the patch"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::{check_overrides, merge_patch};

    #[test]
    fn merge_patch_merges_replaces_and_removes() {
        let mut config = json!({"gears": {"a": {"config": {"x": 1, "y": 2}}, "b": {}}});
        merge_patch(
            &mut config,
            &json!({"gears": {"a": {"config": {"y": 3, "z": 4}}, "b": null, "c": {"k": true}}}),
        );
        assert_eq!(
            config,
            json!({"gears": {"a": {"config": {"x": 1, "y": 3, "z": 4}}, "c": {"k": true}}})
        );
        merge_patch(&mut config, &serde_json::Value::Null);
        assert!(config["gears"]["a"].is_object());
    }

    #[test]
    fn check_overrides_rejects_lease_and_accept_all_patches() {
        check_overrides(&serde_json::Value::Null, "6s").unwrap();
        check_overrides(&json!({"gears": {"eb-test-policy": null}}), "6s").unwrap();
        let lease = json!({"gears": {"service-discovery": {"config": {"lease": {"ttl": "1h"}}}}});
        assert!(check_overrides(&lease, "6s").is_err());
        let removed = json!({"gears": {"service-discovery": {"config": {"lease": null}}}});
        assert!(check_overrides(&removed, "6s").is_err());
        let accept_all =
            json!({"gears": {"static-authn-plugin": {"config": {"mode": "accept_all"}}}});
        assert!(check_overrides(&accept_all, "6s").is_err());
        let dropped = json!({"gears": {"static-authn-plugin": null}});
        assert!(check_overrides(&dropped, "6s").is_err());
    }
}
