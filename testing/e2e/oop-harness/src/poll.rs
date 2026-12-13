//! Bounded polling. Tests never sleep for a fixed time: they poll a condition
//! at a short interval until a deadline.

use std::time::{Duration, Instant};

use anyhow::{Result, ensure};
use tokio::time::sleep;

/// Deadline for a process to start and become ready.
pub const STARTUP: Duration = Duration::from_secs(30);
/// Bound of one HTTP or gRPC call.
pub const CALL: Duration = Duration::from_secs(3);
/// Bound for a child to exit after it was signalled.
pub const REAP: Duration = Duration::from_secs(5);
/// Interval between two probes.
pub const RECHECK: Duration = Duration::from_millis(40);

/// Calls `probe` until it returns `Some`, sleeping [`RECHECK`] between calls,
/// and fails when `deadline` passes. A probe error aborts immediately.
pub async fn until<T, F, Fut>(what: &str, deadline: Duration, mut probe: F) -> Result<T>
where
    F: FnMut() -> Fut,
    Fut: Future<Output = Result<Option<T>>>,
{
    let limit = Instant::now() + deadline;
    loop {
        if let Some(value) = probe().await? {
            return Ok(value);
        }
        ensure!(
            Instant::now() < limit,
            "{what} not ready within {deadline:?}"
        );
        sleep(RECHECK).await;
    }
}

#[cfg(test)]
mod tests {
    use std::time::Duration;

    use super::until;

    #[tokio::test]
    async fn until_returns_the_value_once_the_probe_yields_it() {
        let mut calls = 0;
        let value = until("counter", Duration::from_secs(5), || {
            calls += 1;
            std::future::ready(Ok((calls == 3).then_some(calls)))
        })
        .await
        .unwrap();
        assert_eq!(value, 3);
    }

    #[tokio::test]
    async fn until_fails_at_the_deadline_and_on_a_probe_error() {
        let error = until::<(), _, _>("never", Duration::from_millis(100), || {
            std::future::ready(Ok(None))
        })
        .await
        .unwrap_err();
        assert!(
            error.to_string().contains("never not ready within"),
            "{error}"
        );
        let error = until::<(), _, _>("boom", Duration::from_secs(5), || {
            std::future::ready(Err(anyhow::anyhow!("probe failed")))
        })
        .await
        .unwrap_err();
        assert!(error.to_string().contains("probe failed"));
    }
}
