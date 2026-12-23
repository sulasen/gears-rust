"""Pytest fixtures and helpers for the Policy Engine E2E suite.

The suite runs on a focused server built from ``e2e.yaml``: the policy-engine
gear over SQLite, with the core gears it depends on (types-registry,
tenant-resolver, authz-resolver and the static plugins) from the launcher
defaults. Tokens map to static identities (static-authn-plugin) inside the
static tenant tree (static-tr-plugin)::

    e2e-token-tenant-a -> user 11111111-...ed of tenant 00000000-df51-...953

Tenant A is the root of the tree, so a caller there reaches its own tenant and
every descendant. Each test uses a fresh bundle name, so tests are
order-independent; ``clean_home`` in ``e2e.yaml`` starts every run on an empty
database, so listing and uniqueness do not see another run's content.
"""
from __future__ import annotations

import os
import uuid

import httpx
import pytest

TENANT_A = "00000000-df51-5b42-9538-d2b56b7ee953"
PREFIX = "/policy-engine/v1"

# A wildcard GTS pattern: validation checks its syntax but consults no concrete
# id in types-registry, so the suite needs no seeded catalog entries.
RESOURCE_PATTERN = "gts.cf.core.test.*"

# Defines the boolean `deny` rule the engine requires; compiles cleanly.
VALID_CONTENT = 'package e2e.policy\ndeny := true if input.action == "delete"'
# Defines no `deny` rule at all.
NO_ENTRYPOINT_CONTENT = "package e2e.policy\nallow := true"
# Does not compile.
SYNTAX_ERROR_CONTENT = "package e2e.policy\ndeny :="

GEAR = "policy-engine"


@pytest.fixture(scope="session", autouse=True)
def _check_policy_engine_enabled():
    """Skip all tests unless the focused policy-engine server runs.

    The shared ``make e2e-local`` server does not boot the gear. Run via:
    make e2e-local SUITE=policy-engine (which sets E2E_POLICY_ENGINE=1).
    """
    if not os.getenv("E2E_POLICY_ENGINE"):
        pytest.skip(
            "Policy Engine tests require E2E_POLICY_ENGINE=1 — run via "
            "make e2e-local SUITE=policy-engine",
            allow_module_level=True,
        )


@pytest.fixture
def base_url():
    """API Gateway base URL."""
    return os.getenv("E2E_BASE_URL", "http://localhost:8086")


@pytest.fixture
def pe_url(base_url):
    """Policy Engine REST prefix."""
    return f"{base_url}{PREFIX}"


@pytest.fixture
def tenant_a_headers():
    """Headers for tenant A, the e2e root tenant of the static tree."""
    token = os.getenv("E2E_AUTH_TOKEN", "e2e-token-tenant-a")
    return {"Authorization": f"Bearer {token}"}


def document(
    name: str = "main",
    content: str = VALID_CONTENT,
    resource_types: list[str] | None = None,
    actions: list[str] | None = None,
) -> dict:
    """One policy document as the author writes it."""
    return {
        "name": name,
        "content": content,
        "resource_types": (
            [RESOURCE_PATTERN] if resource_types is None else resource_types
        ),
        "actions": [] if actions is None else actions,
    }


def unique_name(prefix: str = "e2e-pe") -> str:
    """A bundle name no other test in the run shares."""
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


async def create_bundle(client: httpx.AsyncClient, url: str, headers: dict) -> dict:
    """Create a bundle owned by the caller's tenant; return its DTO."""
    resp = await client.post(
        f"{url}/bundles", headers=headers, json={"name": unique_name()}
    )
    assert resp.status_code == 201, resp.text
    assert resp.headers.get("location"), resp.headers
    return resp.json()


async def create_draft(
    client: httpx.AsyncClient, url: str, headers: dict, bundle_id: str
) -> dict:
    """Create a draft version of ``bundle_id``; return its DTO."""
    resp = await client.post(
        f"{url}/bundles/{bundle_id}/versions", headers=headers
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


async def put_content(
    client: httpx.AsyncClient,
    url: str,
    headers: dict,
    bundle_id: str,
    version_id: str,
    documents: list[dict],
) -> httpx.Response:
    """Replace a draft's content; return the raw response for the caller to check."""
    return await client.put(
        f"{url}/bundles/{bundle_id}/versions/{version_id}",
        headers=headers,
        json={"documents": documents},
    )


async def activate(
    client: httpx.AsyncClient, url: str, headers: dict, bundle_id: str, version_id: str
) -> httpx.Response:
    """Activate a draft version; return the raw response."""
    return await client.post(
        f"{url}/bundles/{bundle_id}/versions/{version_id}/activate", headers=headers
    )


async def activate_valid(
    client: httpx.AsyncClient, url: str, headers: dict
) -> tuple[str, str]:
    """Create a bundle with one valid active version; return (bundle_id, version_id)."""
    bundle = await create_bundle(client, url, headers)
    version = await create_draft(client, url, headers, bundle["id"])
    resp = await put_content(
        client, url, headers, bundle["id"], version["id"], [document()]
    )
    assert resp.status_code == 200, resp.text
    resp = await activate(client, url, headers, bundle["id"], version["id"])
    assert resp.status_code == 200, resp.text
    assert resp.json()["state"] == "active", resp.text
    return bundle["id"], version["id"]
