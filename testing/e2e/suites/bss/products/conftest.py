"""E2E fixtures for the bss-products gear.

The suite drives the running ``cf-gears-server`` over HTTP only: SKU authoring,
the publish approval, the versions route and the flat category list, all under
``/bss-products/v1``. Products needs nothing but its own database and the
platform resolvers, so it boots in the shared E2E server (the ``bss-products``
cargo feature; ``config/e2e-local.yaml`` carries its gear block).

The reachability probe below is a **graceful guard**, as in the ledger and
pricebook suites: a server built without ``bss-products`` does not mount these
routes, so the probe 404s and the whole module skips rather than failing for
routes that binary does not serve.
"""

import os
import uuid

import httpx
import pytest

REQUEST_TIMEOUT = 10.0

PRODUCTS = "/bss-products/v1"

# Tenants and principals (must match config/e2e-local.yaml's static-authn-plugin).
TENANT_A_TOKEN = "e2e-token-tenant-a"
# A second principal inside tenant A: the only shape that can approve a unit the
# first principal submitted (the gear's separation of duties).
REVIEWER_TOKEN = "e2e-token-tenant-a-reviewer"
# A different tenant root, for the cross-tenant read.
TENANT_B_TOKEN = "e2e-token-tenant-b"


def _client(token: str | None) -> httpx.Client:
    base_url = os.getenv("E2E_BASE_URL", "http://localhost:8086")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return httpx.Client(base_url=base_url, timeout=REQUEST_TIMEOUT, headers=headers)


@pytest.fixture(scope="session", autouse=True)
def require_products_mounted():
    """Skip the module unless the gear answers an authenticated read.

    The probe is authenticated: the gateway answers 401 (not 404) for an
    unknown path without a token, so only an authenticated 404 says "not
    mounted".
    """
    token = os.getenv("E2E_AUTH_TOKEN", TENANT_A_TOKEN)
    base_url = os.getenv("E2E_BASE_URL", "http://localhost:8086")
    try:
        with _client(token) as client:
            r = client.get(f"{PRODUCTS}/skus")
    except httpx.HTTPError as exc:
        pytest.skip(f"cf-gears-server not reachable at {base_url}: {exc}")
    if r.status_code == 404:
        pytest.skip(
            "the bss-products REST endpoints are not mounted: this server was "
            "built without the `bss-products` cargo feature."
        )


@pytest.fixture
def api():
    """A JSON client bound to the server as tenant A's author."""
    client = _client(os.getenv("E2E_AUTH_TOKEN", TENANT_A_TOKEN))
    try:
        yield client
    finally:
        client.close()


@pytest.fixture
def reviewer():
    """A second principal of tenant A, for the two-person approval."""
    client = _client(os.getenv("E2E_REVIEWER_TOKEN", REVIEWER_TOKEN))
    try:
        yield client
    finally:
        client.close()


@pytest.fixture
def tenant_b():
    """A caller of another tenant, for the cross-tenant read."""
    client = _client(os.getenv("E2E_TENANT_B_TOKEN", TENANT_B_TOKEN))
    try:
        yield client
    finally:
        client.close()


@pytest.fixture
def anonymous():
    """A client with no bearer token, for the authentication gate."""
    client = _client(None)
    try:
        yield client
    finally:
        client.close()


def unique_code() -> str:
    """A per-run SKU code, so reruns never collide on the registry's uniqueness."""
    return f"e2e{uuid.uuid4().hex[:12]}"


def new_sku(**overrides) -> dict:
    """A valid draft SKU body; ``overrides`` replace individual fields."""
    body = {
        "code": unique_code(),
        "name": f"E2E SKU {uuid.uuid4().hex[:8]}",
        "type": "recurring",
        "gl_code": "4010-E2E",
        "tax_category": "standard",
    }
    body.update(overrides)
    return body


def problem_code(body: dict) -> str | None:
    """The machine-readable reason of a canonical problem body.

    A merchant refusal carries its code in ``context.reason`` (the ``aborted``
    and ``permission_denied`` categories); a validation refusal carries one per
    precondition violation, in each violation's ``type``.
    """
    context = body.get("context") or {}
    for container in (context, body):
        reason = container.get("reason")
        if isinstance(reason, str) and reason:
            return reason
    for violation in context.get("violations") or []:
        code = violation.get("type")
        if code:
            return code
    return None


def violations(body: dict) -> list[dict]:
    """The precondition violations of a validation refusal."""
    return (body.get("context") or {}).get("violations") or []
