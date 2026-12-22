"""E2E fixtures for the Construct gear.

This suite is self-managed: Construct declares graph storage as a `deps` gear,
and graph storage is PostgreSQL-only, so the gear cannot run on the shared
`make e2e-local` SQLite-backed server. The suite gates on ``E2E_BINARY`` (set
by ``make e2e-local SUITE=construct``) and Docker, and skips otherwise.

Session setup:

1. start the pinned PostgreSQL + pgvector sidecar graph storage migrates into;
2. render this suite's config with the container's mapped port;
3. start the server on a temporary home (``APP__SERVER__HOME_DIR``) so a data
   root left by an earlier branch cannot answer for this run;
4. wait for ``/readyz`` (every gear's init and readiness).

Tests talk HTTP only, as the shared-server suites do.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

from lib.orchestrator import GearTestEnv
from lib.sidecars import skip_without_docker

from .graph_sidecar import GraphPostgresSidecar

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "config.yaml"
PORT_PLACEHOLDER = "__E2E_GRAPH_PORT__"
SIDECAR = GraphPostgresSidecar

# The port the orchestrator is asked for; it falls back to a free one when a
# concurrent run already holds it.
SERVER_PORT = 8092
REQUEST_TIMEOUT = 5.0

# Must match config.yaml.
TENANT_A = "c0000000-0000-4000-8000-00000000000a"
TENANT_B = "c0000000-0000-4000-8000-00000000000b"
SUBJECT_A = "c0000000-0000-4000-8000-0000000000a1"
SUBJECT_B = "c0000000-0000-4000-8000-0000000000b1"
TOKEN_A = "e2e-construct-token-a"
TOKEN_B = "e2e-construct-token-b"

API = "/construct/v1"


# ── Environment gate ──────────────────────────────────────────────────────

@pytest.fixture(scope="session", autouse=True)
def _require_dedicated_binary():
    if not os.environ.get("E2E_BINARY"):
        pytest.skip(
            "E2E_BINARY not set — run this suite via: make e2e-local SUITE=construct",
            allow_module_level=True,
        )
    skip_without_docker()


def pytest_collection_modifyitems(items):
    """Charge the session's container and startup to its own bounds.

    ``func_only`` keeps pytest.ini's 10 s hard kill on each test body while the
    session fixture's startup cost is not counted against the first test. The
    hook sees every collected item, so it filters to this directory.
    """
    for item in items:
        if HERE not in Path(str(item.fspath)).resolve().parents:
            continue
        if item.get_closest_marker("timeout") is None:
            item.add_marker(pytest.mark.timeout(func_only=True))


# ── Test environment ──────────────────────────────────────────────────────

def _patch_config(config_text: str, env: GearTestEnv) -> str:
    """Substitute the sidecar's mapped port into graph storage's server."""
    for sidecar in env.sidecars:
        if sidecar.name == SIDECAR.name:
            return config_text.replace(PORT_PLACEHOLDER, sidecar.dsn_port)
    raise RuntimeError(
        f"{SIDECAR.name} sidecar missing from GearTestEnv.sidecars"
    )


@pytest.fixture(scope="session")
def gear_test_env() -> Iterator[GearTestEnv]:
    """The server's environment, with a graph database and a home of its own."""
    with tempfile.TemporaryDirectory(prefix="cf-gears-e2e-construct-") as home:
        yield GearTestEnv(
            config_path=CONFIG,
            config_patch=_patch_config,
            port=SERVER_PORT,
            env={"APP__SERVER__HOME_DIR": home},
            sidecars=[SIDECAR()],
            log_suffix="construct",
        )


# ── HTTP helpers ──────────────────────────────────────────────────────────

@pytest.fixture
def construct_url(test_env) -> str:
    """The gear's versioned prefix on the server this session started."""
    return f"{test_env.base_url}{API}"


@pytest.fixture
def client_for(test_env):
    """A client factory bound to the running server, per static token."""
    def _client(token: str | None = None) -> httpx.AsyncClient:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        return httpx.AsyncClient(
            base_url=test_env.base_url,
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
    return _client


def is_problem(body: object, status: int) -> bool:
    """A canonical problem document: a `gts://` type, a title, and the status."""
    return (
        isinstance(body, dict)
        and str(body.get("type", "")).startswith("gts://gts.cf.core.errors.err.v1~")
        and isinstance(body.get("title"), str)
        and body.get("status") == status
    )
