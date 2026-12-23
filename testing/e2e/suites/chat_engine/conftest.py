"""Pytest fixtures for the Chat Engine E2E suite.

The suite runs against the shared e2e server (``config/e2e-local.yaml`` with
the ``chat-engine`` gear enabled). Tokens map to static identities from
``static-authn-plugin`` in the static tenant tree::

    e2e-token-tenant-a -> user 1111..., tenant 0000...df51
    e2e-token-tenant-b -> user 2222..., tenant bbbb...

Every test that creates a session registers it for teardown, which hard-deletes
it (removing the row and its cascade of messages/reactions). Because the shared
server outlives the test, leaving sessions behind would grow the database for
every later suite and every rerun.
"""
from __future__ import annotations

import os

import httpx
import pytest

REQUEST_TIMEOUT = 5.0

TENANT_A_TOKEN = "e2e-token-tenant-a"
TENANT_B_TOKEN = "e2e-token-tenant-b"

TENANT_A_ID = "00000000-df51-5b42-9538-d2b56b7ee953"
USER_A_ID = "11111111-6a88-4768-9dfc-6bcd5187d9ed"


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session", autouse=True)
def _chat_engine_mounted():
    """Skip when no server is up; fail when the gear's routes are absent.

    ``chat-engine`` is listed in the suite's ``e2e.yaml`` features, so a 404
    from the anonymous OpenAPI route means the gear is not mounted in this
    build -- a regression that must fail, not silently skip.
    """
    base_url = os.getenv("E2E_BASE_URL", "http://localhost:8086")
    try:
        resp = httpx.get(f"{base_url}/chat-engine/v1/openapi", timeout=REQUEST_TIMEOUT)
    except httpx.ConnectError:
        pytest.skip(f"e2e server not running at {base_url}")
    except Exception:
        # Timeout or transient error — let the tests decide.
        return
    if resp.status_code == 404:
        pytest.fail(
            "chat-engine is enabled in e2e.yaml but GET /chat-engine/v1/openapi "
            "returned 404 -- its routes are not mounted in this build"
        )


@pytest.fixture
def base_url():
    """API Gateway base URL."""
    return os.getenv("E2E_BASE_URL", "http://localhost:8086")


@pytest.fixture
def api_base(base_url):
    return f"{base_url}/chat-engine/v1"


@pytest.fixture
def sessions_url(api_base):
    return f"{api_base}/sessions"


@pytest.fixture
def auth_headers():
    """Tenant A principal (the default actor for most tests)."""
    return _bearer(TENANT_A_TOKEN)


@pytest.fixture
def tenant_b_headers():
    """A second principal in a different tenant — cross-tenant isolation."""
    return _bearer(TENANT_B_TOKEN)


@pytest.fixture
async def client():
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as c:
        yield c


@pytest.fixture
async def create_session(client, sessions_url, auth_headers):
    """Factory: create a session, returning its body; teardown hard-deletes it."""
    created: list[tuple[dict, str]] = []

    async def _create(headers: dict | None = None, **body) -> dict:
        h = headers or auth_headers
        resp = await client.post(sessions_url, headers=h, json=body)
        assert resp.status_code == 201, f"create session: {resp.status_code} {resp.text}"
        entry = resp.json()
        created.append((h, entry["session_id"]))
        return entry

    yield _create

    for headers, session_id in reversed(created):
        try:
            await client.delete(
                f"{sessions_url}/{session_id}",
                headers=headers,
                params={"hard": "true"},
            )
        except httpx.RequestError:
            break
