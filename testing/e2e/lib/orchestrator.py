"""Gear test environment orchestrator.

Each test gear declares its infrastructure needs via a `GearTestEnv`.
The `test_env` session fixture reads it, starts sidecars, builds/configures/
starts the server, and yields a `RunningTestEnv` for tests to use.
"""

from __future__ import annotations

import atexit
import os
import re
import socket
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Protocol, runtime_checkable

import pytest

try:
    import fcntl
except ImportError:  # Windows: port claims fall back to the availability check.
    fcntl = None  # type: ignore[assignment]

from lib.budgets import SERVER_STARTUP_TIMEOUT_SECS


# ── Defaults ──────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).resolve().parents[3]  # testing/e2e/lib -> repo root
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "e2e-local.yaml"
DEFAULT_PORT = 8086


# ── Sidecar protocol ─────────────────────────────────────────────────────

@runtime_checkable
class SidecarProtocol(Protocol):
    name: str
    port: int | None

    def start(self) -> None: ...
    def stop(self) -> None: ...


# ── GearTestEnv ─────────────────────────────────────────────────────────

@dataclass
class GearTestEnv:
    """Declarative description of what a test gear needs from the server."""

    # Binary — path or name. Resolved via E2E_BINARY env var, then this field.
    binary: str = "cf-gears-example-server"

    # Config
    config_path: Path | None = None  # None = config/e2e-local.yaml
    config_patch: Callable[[str, "GearTestEnv"], str] | None = None

    # Server
    # The configured port is preferred; `test_env` falls back to a free one when
    # another suite already holds it (see `_choose_port`).
    port: int = DEFAULT_PORT
    # Tests need completed preparation; lifecycle scenarios can opt into /healthz.
    health_path: str = "/readyz"
    health_timeout: int = SERVER_STARTUP_TIMEOUT_SECS
    env: dict[str, str] = field(default_factory=dict)

    # Sidecars
    sidecars: list[Any] = field(default_factory=list)  # list[SidecarProtocol]

    # Logging — default uses port to avoid collisions between parallel runs.
    log_suffix: str | None = None  # e.g. "mini-chat" → cf-gears-e2e-8087-mini-chat.log


# ── RunningTestEnv ────────────────────────────────────────────────────────

@dataclass
class RunningTestEnv:
    """Yielded by the test_env fixture — provides access to the running server."""
    base_url: str
    env: GearTestEnv
    sidecars: dict[str, Any]  # name -> sidecar handle


# ── Server lifecycle helpers ──────────────────────────────────────────────

_server_proc: subprocess.Popen | None = None


def _stop_own_server() -> None:
    """Stop only the server process we started. Never pkill — other servers may be running."""
    global _server_proc
    if _server_proc is not None:
        _server_proc.terminate()
        try:
            _server_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _server_proc.kill()
            _server_proc.wait(timeout=3)
        _server_proc = None


atexit.register(_stop_own_server)


def _resolve_binary(env: GearTestEnv) -> Path:
    """Resolve the server binary path.

    Priority:
    1. E2E_BINARY env var (explicit path — CI or developer override)
    2. env.binary as absolute path (if it is one)
    3. env.binary looked up in PATH
    """
    from shutil import which

    env_binary = os.environ.get("E2E_BINARY")
    if env_binary:
        p = Path(env_binary)
        if p.exists():
            print(f"[orchestrator] Using E2E_BINARY={p}")
            return p
        pytest.fail(f"E2E_BINARY={env_binary} does not exist")

    # Absolute or relative path
    p = Path(env.binary)
    if p.exists():
        print(f"[orchestrator] Using binary: {p}")
        return p

    # Search PATH
    found = which(env.binary)
    if found:
        print(f"[orchestrator] Found in PATH: {found}")
        return Path(found)

    pytest.fail(
        f"Binary not found: {env.binary}\n"
        f"Set E2E_BINARY env var or build first:\n"
        f"  make build"
    )


def _port_is_free(port: int) -> bool:
    """True when nothing is listening on `port` on any interface."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        # Ignore lingering TIME_WAIT connections from a previous run; a live
        # listener still makes bind fail.
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("0.0.0.0", port))
        except OSError:
            return False
    return True


def _free_port() -> int:
    """An ephemeral port the OS is willing to hand out right now."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


# Held open for the session so the OS lock lasts until the process exits.
_port_claims: list[Any] = []

# preferred port -> the port actually chosen. A caller can ask twice (a suite's
# conftest at import, then `test_env`); returning the same choice keeps them in
# agreement and avoids a second `flock` of a lock this process already holds,
# which the OS would deny.
_chosen_ports: dict[int, int] = {}


def _claim_port(port: int) -> bool:
    """Atomically claim `port` for this process, so a concurrent run backs off.

    `_port_is_free` alone races: two suites starting together can both see the
    preferred port free before either has started its server. The lock makes the
    claim exclusive and is released when the process exits.
    """
    if fcntl is None:
        return True
    lock = Path(tempfile.gettempdir()) / f"cf-gears-e2e-port-{port}.lock"
    fh = open(lock, "w")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return False
    _port_claims.append(fh)
    return True


def _choose_port(preferred: int) -> int:
    """Use the suite's port when it is free, else a free one.

    A single run keeps the port it has always used; a second suite started
    alongside it gets an ephemeral port instead of colliding. Idempotent: the
    same `preferred` yields the same port for the life of the process.
    """
    if preferred in _chosen_ports:
        return _chosen_ports[preferred]
    if _port_is_free(preferred) and _claim_port(preferred):
        _chosen_ports[preferred] = preferred
        return preferred
    port = _free_port()
    print(f"[orchestrator] Port {preferred} is in use; using free port {port}")
    _chosen_ports[preferred] = port
    return port


_BIND_ADDR_RE = re.compile(r'(?m)^([ \t]*bind_addr[ \t]*:[ \t]*"?[^"\s:]+:)(\d+)')
_API_GATEWAY_HEADER_RE = re.compile(r"(?m)^(?P<indent>[ \t]*)api-gateway[ \t]*:\r?$")


def _block_span(config_text: str, header: re.Match) -> tuple[int, int]:
    """Span from `header` to the end of the indented block it introduces."""
    indent = len(header.group("indent"))
    start = header.end()
    end = len(config_text)
    pos = start
    for line in config_text[start:].splitlines(keepends=True):
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            line_indent = len(line) - len(line.lstrip(" \t"))
            if line_indent <= indent:
                end = pos
                break
        pos += len(line)
    return start, end


def _api_gateway_block(config_text: str) -> tuple[int, int] | None:
    """Span of the ``api-gateway`` gear's config block, or None.

    The orchestrator moves only the gateway's own listener. A config can carry
    more than one ``bind_addr`` (a separate health listener, another gear), and
    those must keep the ports their config or ``config_patch`` gave them.
    ``api-gateway`` also names a log target, so the block is recognised by the
    ``bind_addr`` it holds, not by name alone.
    """
    for header in _API_GATEWAY_HEADER_RE.finditer(config_text):
        start, end = _block_span(config_text, header)
        if _BIND_ADDR_RE.search(config_text[start:end]):
            return start, end
    return None


def _listener_span(config_text: str) -> tuple[int, int]:
    """Where the server's own ``bind_addr`` lives.

    Scoped to the ``api-gateway`` gear; a config without one is searched whole,
    so the single ``bind_addr`` such a config may carry still moves.
    """
    return _api_gateway_block(config_text) or (0, len(config_text))


def _apply_bind_addr(config_text: str, port: int) -> str:
    """Point the gateway's listener at `port`, keeping its host.

    Only the first ``bind_addr`` of the gateway block is rewritten. Applied
    before the suite's ``config_patch``, so a patch that deliberately sets a
    different port is not overwritten.
    """
    start, end = _listener_span(config_text)
    segment, count = _BIND_ADDR_RE.subn(
        lambda m: f"{m.group(1)}{port}", config_text[start:end], count=1,
    )
    if count == 0:
        return config_text
    return config_text[:start] + segment + config_text[end:]


def _bind_addr_port(config_text: str) -> int | None:
    """The port the gateway's listener ended up on, or None when it has none."""
    start, end = _listener_span(config_text)
    match = _BIND_ADDR_RE.search(config_text[start:end])
    return int(match.group(2)) if match else None


def _prepare_config(env: GearTestEnv) -> Path:
    """Load config, move the listener, apply patches, write to temp file."""
    config_src = env.config_path or DEFAULT_CONFIG
    if not config_src.exists():
        pytest.fail(f"Config not found: {config_src}")

    config_text = config_src.read_text()

    # Move the listener before the patch runs so a patch that deliberately sets
    # a different port keeps it.
    config_text = _apply_bind_addr(config_text, env.port)

    if env.config_patch:
        config_text = env.config_patch(config_text, env)

    # Follow the port the listener actually ended up on: the health check, the
    # log name and the published base URL must point at the server that starts.
    # (Port 0 means "let the OS choose", which nothing here can poll, so it is
    # left alone.)
    effective_port = _bind_addr_port(config_text)
    if effective_port and effective_port != env.port:
        print(f"[orchestrator] Config moves the listener to port {effective_port}")
        env.port = effective_port

    tmp = tempfile.NamedTemporaryFile(
        prefix="e2e-config-", suffix=".yaml", mode="w", delete=False,
    )
    tmp.write(config_text)
    tmp.close()
    return Path(tmp.name)


def _log_path(env: GearTestEnv) -> Path:
    """Derive log file path — uses port to avoid collisions between parallel runs."""
    logs_dir = PROJECT_ROOT / "testing" / "e2e" / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    suffix = f"-{env.log_suffix}" if env.log_suffix else ""
    return logs_dir / f"cf-gears-e2e-{env.port}{suffix}.log"


def _start_server(binary: Path, config: Path, env: GearTestEnv) -> subprocess.Popen:
    """Start the server process."""
    global _server_proc

    log = _log_path(env)
    log_fh = open(log, "w")
    proc_env = {**os.environ, **env.env}
    # `E2E_BASE_URL` points the tests at a server; this process starts its own,
    # so a launcher-set value must not be inherited and mistaken for the
    # server's own address. A suite that wants the server to see it can pass it
    # through `env.env`.
    if "E2E_BASE_URL" not in env.env:
        proc_env.pop("E2E_BASE_URL", None)

    proc = subprocess.Popen(
        [str(binary), "--config", str(config), "run"],
        cwd=str(PROJECT_ROOT),
        stdout=log_fh,
        stderr=subprocess.STDOUT,
        env=proc_env,
    )
    _server_proc = proc
    print(f"[orchestrator] Server started (pid={proc.pid}, port={env.port}, log={log})")
    return proc


def _wait_healthy(env: GearTestEnv) -> None:
    """Poll health endpoint until success or timeout."""
    import httpx

    url = f"http://localhost:{env.port}{env.health_path}"
    deadline = time.monotonic() + env.health_timeout

    while time.monotonic() < deadline:
        try:
            r = httpx.get(url, timeout=3)
            if r.status_code == 200:
                print(f"[orchestrator] Server healthy: {url}")
                return
        except httpx.ConnectError:
            pass
        time.sleep(1)

    log = _log_path(env)
    log_tail = ""
    if log.exists():
        log_tail = log.read_text()[-3000:]
    pytest.fail(
        f"Server did not become healthy within {env.health_timeout}s.\n"
        f"Health URL: {url}\n"
        f"Log tail:\n{log_tail}"
    )


# ── test_env fixture ──────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def test_env(gear_test_env: GearTestEnv):
    """Orchestrate the full server lifecycle for a test gear.

    0. Pick a port
    1. Start sidecars (so ports are known)
    2. Prepare config (port + sidecar ports injected via config_patch)
    3. Resolve binary (from E2E_BINARY or PATH)
    4. Start server
    5. Wait for health
    6. Yield RunningTestEnv
    7. Teardown: stop server, stop sidecars
    """
    env = gear_test_env

    # 0. Pick the port — the configured one, or a free one when it is taken.
    #    The port travels on `RunningTestEnv.base_url`; it is deliberately not
    #    written to `E2E_BASE_URL`, which would redirect the whole process (and
    #    a launcher-set value would be lost) instead of just this session.
    env.port = _choose_port(env.port)

    sidecar_handles: dict[str, Any] = {}
    started: list[Any] = []
    try:
        # 1. Start sidecars
        for sc in env.sidecars:
            sc.start()
            started.append(sc)
            sidecar_handles[sc.name] = sc

        # 2. Prepare config (a patch may move the listener off the chosen port)
        config_path = _prepare_config(env)

        # 3. Resolve binary
        binary_path = _resolve_binary(env)

        # 4. Start server
        proc = _start_server(binary_path, config_path, env)

        # 5. Health check
        _wait_healthy(env)

        yield RunningTestEnv(
            base_url=f"http://localhost:{env.port}",
            env=env,
            sidecars=sidecar_handles,
        )
    finally:
        # 6. Teardown — only kill OUR server, not the shared CI server
        _stop_own_server()
        for sc in reversed(started):
            sc.stop()


@pytest.fixture(scope="session")
def gear_test_env() -> GearTestEnv:
    """Default gear test environment. Override in gear conftest for custom needs."""
    return GearTestEnv()
