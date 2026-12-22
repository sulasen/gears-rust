use toolkit_canonical_errors::{CanonicalError, ResourceErrorBuilder};

use crate::domain::error::DomainError;

/// `context.resource_type` for settings-resource errors.
///
/// The PRD pins this to the prefix-free GTS type id, so it is a plain literal
/// rather than a `gts_id!("...")` argument: `gts_id!` always prepends the
/// configured `gts.` prefix and `#[resource_error]` validates against that
/// prefixed form, which would surface as `gts.cf.…` on the wire.
const RESOURCE_TYPE: &str = "cf.simple_user_settings.settings.user.v1~";

impl From<DomainError> for CanonicalError {
    // Flat match on the domain enum is the whole point of this conversion;
    // the structured `tracing::*!` macros count toward cognitive complexity
    // but splitting the arms into helpers would just hide the mapping.
    #[allow(clippy::cognitive_complexity)]
    fn from(e: DomainError) -> Self {
        // The settings resource is keyed off the caller's identity, so the
        // resource_name is always the literal "self" — i.e. the authenticated
        // user's own settings record.
        match e {
            DomainError::NotFound => {
                ResourceErrorBuilder::__not_found(RESOURCE_TYPE, "Settings not found")
                    .with_resource("self")
                    .create()
            }
            DomainError::Validation { field, message } => {
                ResourceErrorBuilder::__invalid_argument(RESOURCE_TYPE, "Request validation failed")
                    .with_field_violation(field, message, "VALIDATION_ERROR")
                    .create()
            }
            DomainError::Forbidden(msg) => {
                tracing::warn!(msg = %msg, "simple-user-settings access forbidden");
                // Mask as not_found so the response does not disclose that the
                // resource exists but is out of scope for the caller.
                ResourceErrorBuilder::__not_found(
                    RESOURCE_TYPE,
                    "Settings not found or not accessible",
                )
                .with_resource("self")
                .create()
            }
            // Distinct from `Validation` on purpose: the request is fine, the
            // caller has to free room first. The quota code lets a client tell
            // "delete something" apart from "fix the key".
            DomainError::LimitReached(msg) => {
                ResourceErrorBuilder::__resource_exhausted(RESOURCE_TYPE, msg.clone())
                    .with_quota_violation("NAMED_SETTINGS_PER_USER", msg)
                    .create()
            }
            DomainError::Internal(msg) => {
                tracing::error!(msg = %msg, "simple-user-settings internal error");
                CanonicalError::internal(msg).create()
            }
            DomainError::Database(db_err) => {
                tracing::error!(error = ?db_err, "simple-user-settings database error");
                CanonicalError::internal(db_err.to_string()).create()
            }
        }
    }
}
