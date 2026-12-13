// Created: 2026-04-16 by Constructor Tech
// @cpt-dod:cpt-cf-resource-group-dod-sdk-foundation-sdk-traits:p1
//! SDK trait contracts for the resource-group gear.
//!
//! Both traits are `#[toolkit::contract]`s: the same trait serves in-process
//! consumption (the gear registers a local implementation in `ClientHub`) and
//! out-of-process consumption (the REST clients generated from the
//! [`rest`](crate::rest) projections). A consumer never branches on the binding
//! mode.
//!
//! The context type of each trait is its authentication plane
//! (`cpt-cf-adr-two-plane-auth`):
//!
//! - [`ResourceGroupApi`] takes the caller's tenant [`SecurityContext`]; over
//!   REST its bearer token is forwarded and RG authorizes the original caller.
//! - [`PlatformResourceGroupReadApi`] takes a [`PlatformSecurityContext`]; its
//!   reads bypass authorization, so over REST they accept only a workload's
//!   internal credential, never a tenant bearer.

use toolkit_security::{PlatformSecurityContext, SecurityContext};

use toolkit_odata::{ODataQuery, Page};
use uuid::Uuid;

use toolkit_canonical_errors::CanonicalError;

use crate::models::{
    CreateGroupRequest, ResourceGroup, ResourceGroupMembership, ResourceGroupWithDepth,
    UpdateGroupRequest,
};

/// Former name of [`ResourceGroupApi`], kept so existing callers compile.
///
/// `ClientHub` keys by the trait, so `get::<dyn ResourceGroupClient>()` and
/// `get::<dyn ResourceGroupApi>()` resolve the same registration.
pub use self::ResourceGroupApi as ResourceGroupClient;

/// Contract for resource groups and memberships, authorized as the caller.
///
/// RG type definitions are not part of this contract: the types registry is
/// their only catalogue, and owners publish them (`gts_publication`).
///
/// Consumers obtain this from `ClientHub`:
/// ```ignore
/// let client = hub.get::<dyn ResourceGroupApi>()?;
/// let group = client.get_group(&ctx, group_id).await?;
/// ```
///
/// This is a **tenant-plane** contract: every operation runs under the
/// caller's `SecurityContext` and RG enforces the PDP's scope for it. Over
/// REST the generated client forwards the context's bearer token, so a context
/// without one (a system actor built in code) is rejected as unauthenticated.
///
/// # Error envelope
///
/// Per [ADR 0005][adr] every fallible method returns
/// `Result<_, CanonicalError>`. The single authoritative AIP-193 ladder
/// (`From<DomainError> for CanonicalError`) lives in the impl crate's
/// `api::rest::error`; this trait surfaces that envelope unchanged, in process
/// and over REST alike (the REST route renders it as an RFC 9457 problem and
/// the generated client restores the same variant).
/// Consumers may propagate it, or opt into the typed
/// [`ResourceGroupError`](crate::ResourceGroupError) projection
/// (`From<CanonicalError>`) for flat dispatch — see its gear docs for
/// the dispatch table and the three integration patterns.
///
/// [adr]: https://github.com/constructorfabric/gears-rust/blob/main/docs/arch/errors/ADR/0005-cpt-cf-adr-sdk-canonical-projection.md
#[toolkit::contract(gear = "resource-group", version = "v1")]
pub trait ResourceGroupApi: Send + Sync {
    // -- Group lifecycle --

    /// Create a new resource group.
    #[idempotency(NonIdempotentWrite)]
    async fn create_group(
        &self,
        ctx: &SecurityContext,
        request: CreateGroupRequest,
    ) -> Result<ResourceGroup, CanonicalError>;

    /// Get a resource group by ID.
    #[idempotency(SafeRead)]
    async fn get_group(
        &self,
        ctx: &SecurityContext,
        group_id: Uuid,
    ) -> Result<ResourceGroup, CanonicalError>;

    /// List resource groups with `OData` filtering and cursor-based pagination.
    #[idempotency(SafeRead)]
    async fn list_groups(
        &self,
        ctx: &SecurityContext,
        query: &ODataQuery,
    ) -> Result<Page<ResourceGroup>, CanonicalError>;

    /// Update a resource group (full replacement).
    #[idempotency(IdempotentWrite)]
    async fn update_group(
        &self,
        ctx: &SecurityContext,
        group_id: Uuid,
        request: UpdateGroupRequest,
    ) -> Result<ResourceGroup, CanonicalError>;

    /// Delete a resource group (non-cascade).
    ///
    /// The call fails with `FailedPrecondition` (`Subject::ActiveReferences`)
    /// if the group has child
    /// groups or active memberships. For force-cascade behaviour use
    /// [`Self::delete_group_cascade`].
    #[idempotency(IdempotentWrite)]
    async fn delete_group(
        &self,
        ctx: &SecurityContext,
        group_id: Uuid,
    ) -> Result<(), CanonicalError>;

    /// Force-delete a resource group, cascading into the entire subtree:
    /// every descendant group, every membership row for those groups, and
    /// every closure-table row anchored at this group. Mirrors the
    /// `force=true` REST flag.
    ///
    /// Intended for **cross-gear cleanup paths** -- e.g. the AM
    /// tenant-hard-delete cascade hook that tears down all user-group
    /// state for a tenant before the `tenants` row is removed. Most
    /// consumers want [`Self::delete_group`] (the non-cascade variant)
    /// and surface `FailedPrecondition` (`Subject::ActiveReferences`) to the caller as 409.
    ///
    /// Implementations that cannot cascade (e.g. inert test fakes) are
    /// expected to delegate to [`Self::delete_group`], so a group with
    /// children or memberships still fails with `FailedPrecondition`
    /// (`Subject::ActiveReferences`), mirroring the non-cascade contract.
    #[idempotency(IdempotentWrite)]
    async fn delete_group_cascade(
        &self,
        ctx: &SecurityContext,
        group_id: Uuid,
    ) -> Result<(), CanonicalError>;

    /// Get descendants of a reference group (depth >= 0).
    #[idempotency(SafeRead)]
    async fn get_group_descendants(
        &self,
        ctx: &SecurityContext,
        group_id: Uuid,
        query: &ODataQuery,
    ) -> Result<Page<ResourceGroupWithDepth>, CanonicalError>;

    /// Get ancestors of a reference group (depth <= 0).
    #[idempotency(SafeRead)]
    async fn get_group_ancestors(
        &self,
        ctx: &SecurityContext,
        group_id: Uuid,
        query: &ODataQuery,
    ) -> Result<Page<ResourceGroupWithDepth>, CanonicalError>;

    // -- Membership lifecycle --

    /// Add a membership link between a resource and a group.
    ///
    /// A group outside the caller's scope is reported as not found, exactly
    /// like a missing one.
    /// The UTF-8 byte length of `resource_id` must not exceed
    /// [`crate::MAX_MEMBERSHIP_RESOURCE_ID_BYTES`].
    #[idempotency(NonIdempotentWrite)]
    async fn add_membership(
        &self,
        ctx: &SecurityContext,
        group_id: Uuid,
        resource_type: &str,
        resource_id: &str,
    ) -> Result<ResourceGroupMembership, CanonicalError>;

    /// Remove a membership link.
    ///
    /// The caller's scope for `delete` on the membership resource type is applied
    /// through the owning group: a membership whose group is outside that scope is
    /// reported as not found, exactly like a missing one. A caller that treats not
    /// found as "already removed" must enumerate groups under a scope no wider
    /// than its membership `delete` scope, otherwise it reports success while the
    /// row remains.
    #[idempotency(IdempotentWrite)]
    async fn remove_membership(
        &self,
        ctx: &SecurityContext,
        group_id: Uuid,
        resource_type: &str,
        resource_id: &str,
    ) -> Result<(), CanonicalError>;

    /// Remove links for one resource in one group under the membership delete scope.
    /// Matches the base GTS type and its descendants. Returns `NotFound` if no visible link matches.
    /// Implementations without family-aware deletion report `Unimplemented`.
    #[idempotency(IdempotentWrite)]
    async fn remove_resource_memberships(
        &self,
        ctx: &SecurityContext,
        group_id: Uuid,
        type_family: &str,
        resource_id: &str,
    ) -> Result<(), CanonicalError>;

    /// List memberships with `OData` filtering and cursor-based pagination.
    ///
    /// Only memberships of groups inside the caller's scope are returned.
    #[idempotency(SafeRead)]
    async fn list_memberships(
        &self,
        ctx: &SecurityContext,
        query: &ODataQuery,
    ) -> Result<Page<ResourceGroupMembership>, CanonicalError>;
}

// @cpt-dod:cpt-cf-resource-group-dod-integration-auth-read-service:p1
/// Narrow read-only contract for group data, used by policy information
/// consumers (`AuthZ` resolver plugin, tenant-resolver RG plugin, and an
/// in-process `AuthZ` PDP), formerly `ResourceGroupReadHierarchy`.
///
/// Scope is deliberately "reads only": hierarchy walks anchored at a reference
/// group (ancestors / descendants with depth), flat OData-filtered group
/// listing, single-group existence lookup, and membership listing. Writes
/// remain the responsibility of [`ResourceGroupApi`].
///
/// The listing method (`list_groups`) is what allows consumers to fetch several
/// groups by id in a single round-trip (`id in (id1, id2, …)`), which is the
/// batch read pattern the tenant-resolver RG plugin uses for
/// `get_tenants(&[TenantId])`.
///
/// `get_group` and `list_memberships` back an in-process `AuthZ` PDP's
/// scope-existence checks and group-membership resolution. Such a consumer
/// invokes them while *being* the PDP, so — like the other reads here — they
/// MUST bypass the `PolicyEnforcer`; routing them through it would re-enter the
/// PDP and recurse. Implementations therefore resolve them unscoped (no tenant
/// `AccessScope`); the caller supplies any subject/tenant `OData` filter and
/// owns tenant scoping.
///
/// Because nothing here is authorized per caller, this is a **platform-plane**
/// contract (`cpt-cf-adr-two-plane-auth`): `ctx` is a compile-time plane
/// marker, not an identity. Over REST the generated client attaches the
/// process's internal (service-identity) credential, sourced below the
/// contract layer, and the routes refuse a tenant bearer. In process, callers
/// that hold no real [`PlatformSecurityContext`] pass
/// [`PlatformSecurityContext::outbound_marker`].
///
/// # Error envelope
///
/// Like [`ResourceGroupApi`], every fallible method returns
/// `Result<_, CanonicalError>` per [ADR 0005]; consumers may project it
/// into the typed [`ResourceGroupError`](crate::ResourceGroupError) view.
///
/// [ADR 0005]: https://github.com/constructorfabric/gears-rust/blob/main/docs/arch/errors/ADR/0005-cpt-cf-adr-sdk-canonical-projection.md
#[toolkit::contract(gear = "resource-group", version = "v1")]
pub trait PlatformResourceGroupReadApi: Send + Sync {
    /// Get descendants of a reference group (depth >= 0).
    #[idempotency(SafeRead)]
    async fn get_group_descendants(
        &self,
        ctx: &PlatformSecurityContext,
        group_id: Uuid,
        query: &ODataQuery,
    ) -> Result<Page<ResourceGroupWithDepth>, CanonicalError>;

    /// Get ancestors of a reference group (depth <= 0).
    #[idempotency(SafeRead)]
    async fn get_group_ancestors(
        &self,
        ctx: &PlatformSecurityContext,
        group_id: Uuid,
        query: &ODataQuery,
    ) -> Result<Page<ResourceGroupWithDepth>, CanonicalError>;

    /// List resource groups with `OData` filtering and cursor-based pagination.
    ///
    /// Mirrors [`ResourceGroupApi::list_groups`] without the caller's scope.
    /// Exposed on the narrow contract so plugin consumers can perform batch
    /// reads (e.g. `id in (...)` filters) without pulling in the full client
    /// surface.
    #[idempotency(SafeRead)]
    async fn list_groups(
        &self,
        ctx: &PlatformSecurityContext,
        query: &ODataQuery,
    ) -> Result<Page<ResourceGroup>, CanonicalError>;

    /// Get a single resource group by ID (existence + tenant-ownership check).
    ///
    /// Backs PDP scope validation (`/tenants/{t}/resourceGroups/{rg}`): the
    /// consumer reads the group and compares `tenant_id` itself. Resolved
    /// unscoped — see the trait-level note.
    #[idempotency(SafeRead)]
    async fn get_group(
        &self,
        ctx: &PlatformSecurityContext,
        group_id: Uuid,
    ) -> Result<ResourceGroup, CanonicalError>;

    /// List memberships with `OData` filtering and cursor-based pagination.
    ///
    /// Backs PDP group-membership resolution. The caller MUST supply a
    /// subject-scoped filter (e.g. `resource_id eq '<subject_id>'`); omitting it
    /// returns every membership row. Resolved unscoped — see the trait-level note.
    #[idempotency(SafeRead)]
    async fn list_memberships(
        &self,
        ctx: &PlatformSecurityContext,
        query: &ODataQuery,
    ) -> Result<Page<ResourceGroupMembership>, CanonicalError>;
}
