"""Unit tests for the orchestrator's port and ``bind_addr`` handling.

    python -m pytest testing/e2e/lib/test_orchestrator_ports.py

These exercise the helpers directly: no server is built or started.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from lib import orchestrator


# Shaped like the e2e configs: the gateway listener, a second listener in the
# same gear, and another gear with a ``bind_addr`` of its own.
MULTI_LISTENER_CONFIG = '''\
server:
  home_dir: "~/.cf-gears"
logging:
  gears:
    api-gateway:
      console_level: info
gears:
  api-gateway:
    config:
      bind_addr: "0.0.0.0:8086"
      prefix_path: "/cf"
      health:
        serve: separate
        bind_addr: "127.0.0.1:9000"
  grpc-hub:
    config:
      bind_addr: "127.0.0.1:9999"
'''


@pytest.fixture(autouse=True)
def _reset_module_state():
    """Isolate the process-wide caches the helpers keep."""
    orchestrator._chosen_ports.clear()
    yield
    for fh in orchestrator._port_claims:
        fh.close()
    orchestrator._port_claims.clear()
    orchestrator._chosen_ports.clear()


# ── _apply_bind_addr / _bind_addr_port ────────────────────────────────────

def test_apply_bind_addr_moves_only_the_api_gateway_listener():
    out = orchestrator._apply_bind_addr(MULTI_LISTENER_CONFIG, 12345)

    assert 'bind_addr: "0.0.0.0:12345"' in out
    # A second listener in the same gear, and another gear's listener, keep the
    # ports their config set.
    assert 'bind_addr: "127.0.0.1:9000"' in out
    assert 'bind_addr: "127.0.0.1:9999"' in out


def test_apply_bind_addr_keeps_the_host_and_quoting():
    out = orchestrator._apply_bind_addr(MULTI_LISTENER_CONFIG, 12345)
    assert "0.0.0.0:12345" in out


def test_bind_addr_port_reads_the_rewritten_listener():
    out = orchestrator._apply_bind_addr(MULTI_LISTENER_CONFIG, 12345)
    assert orchestrator._bind_addr_port(out) == 12345


def test_config_without_a_gateway_still_moves_its_single_listener():
    text = 'gears:\n  grpc-hub:\n    config:\n      bind_addr: "127.0.0.1:9999"\n'
    out = orchestrator._apply_bind_addr(text, 12345)
    assert 'bind_addr: "127.0.0.1:12345"' in out
    assert orchestrator._bind_addr_port(out) == 12345


def test_bind_addr_port_is_none_without_a_listener():
    assert orchestrator._bind_addr_port("server:\n  home_dir: /tmp\n") is None


# ── _prepare_config ordering ──────────────────────────────────────────────

def test_prepare_config_lets_the_patch_keep_its_own_port(tmp_path):
    """A ``config_patch`` that deliberately sets a port is not collapsed onto
    ``env.port``; the harness follows the port the config ends up with."""
    config = tmp_path / "base.yaml"
    config.write_text(MULTI_LISTENER_CONFIG)

    def patch(text: str, env: orchestrator.GearTestEnv) -> str:
        # The orchestrator moved the listener to the chosen port first.
        assert 'bind_addr: "0.0.0.0:8086"' in text
        return text.replace('bind_addr: "0.0.0.0:8086"', 'bind_addr: "0.0.0.0:7777"')

    env = orchestrator.GearTestEnv(config_path=config, config_patch=patch, port=8086)
    prepared = orchestrator._prepare_config(env)
    text = prepared.read_text()

    assert 'bind_addr: "0.0.0.0:7777"' in text
    assert env.port == 7777


def test_prepare_config_moves_the_listener_when_the_patch_is_silent(tmp_path):
    config = tmp_path / "base.yaml"
    config.write_text(MULTI_LISTENER_CONFIG)

    env = orchestrator.GearTestEnv(config_path=config, port=12345)
    text = orchestrator._prepare_config(env).read_text()

    assert 'bind_addr: "0.0.0.0:12345"' in text
    assert env.port == 12345


# ── _choose_port / _claim_port ────────────────────────────────────────────

def test_choose_port_keeps_the_preferred_port_when_it_is_free(monkeypatch):
    monkeypatch.setattr(orchestrator, "_port_is_free", lambda port: True)
    monkeypatch.setattr(orchestrator, "_claim_port", lambda port: True)
    monkeypatch.setattr(
        orchestrator, "_free_port", lambda: pytest.fail("the fallback must not run"),
    )

    assert orchestrator._choose_port(8086) == 8086


def test_choose_port_falls_back_when_the_preferred_port_is_taken(monkeypatch):
    monkeypatch.setattr(orchestrator, "_port_is_free", lambda port: False)
    monkeypatch.setattr(
        orchestrator, "_claim_port", lambda port: pytest.fail("a busy port must not be claimed"),
    )
    monkeypatch.setattr(orchestrator, "_free_port", lambda: 54321)

    assert orchestrator._choose_port(8086) == 54321


def test_choose_port_falls_back_when_another_run_holds_the_claim(monkeypatch):
    monkeypatch.setattr(orchestrator, "_port_is_free", lambda port: True)
    monkeypatch.setattr(orchestrator, "_claim_port", lambda port: False)
    monkeypatch.setattr(orchestrator, "_free_port", lambda: 54321)

    assert orchestrator._choose_port(8086) == 54321


def test_choose_port_is_idempotent(monkeypatch):
    """A suite that picks a port at conftest import and `test_env` that asks
    again must get one port, claimed once."""
    claims: list[int] = []

    def claim(port: int) -> bool:
        claims.append(port)
        return True

    monkeypatch.setattr(orchestrator, "_port_is_free", lambda port: True)
    monkeypatch.setattr(orchestrator, "_claim_port", claim)

    assert orchestrator._choose_port(8086) == 8086
    assert orchestrator._choose_port(8086) == 8086
    assert claims == [8086]


@pytest.mark.skipif(orchestrator.fcntl is None, reason="flock is POSIX-only")
def test_claim_port_is_exclusive(monkeypatch, tmp_path):
    monkeypatch.setattr(orchestrator.tempfile, "gettempdir", lambda: str(tmp_path))

    assert orchestrator._claim_port(49191) is True
    # A second claim -- another suite in another process -- is refused.
    assert orchestrator._claim_port(49191) is False


def test_choose_port_uses_a_real_held_claim_as_the_fallback(monkeypatch, tmp_path):
    monkeypatch.setattr(orchestrator.tempfile, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(orchestrator, "_port_is_free", lambda port: True)
    monkeypatch.setattr(orchestrator, "_free_port", lambda: 54321)

    assert orchestrator._claim_port(8086) is True
    assert orchestrator._choose_port(8086) == 54321


# ── _start_server environment ────────────────────────────────────────────

class _FakeProc:
    pid = 0

    def terminate(self) -> None:
        pass

    def wait(self, timeout: int | None = None) -> int:
        return 0

    def kill(self) -> None:
        pass


def _capture_server_env(monkeypatch, tmp_path, env: orchestrator.GearTestEnv) -> dict:
    captured: dict = {}

    def fake_popen(args, **kwargs):
        captured.update(kwargs)
        return _FakeProc()

    monkeypatch.setattr(orchestrator.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(orchestrator, "_log_path", lambda _env: tmp_path / "server.log")
    try:
        orchestrator._start_server(Path("/bin/true"), tmp_path / "config.yaml", env)
    finally:
        orchestrator._server_proc = None
    return captured["env"]


def test_start_server_does_not_inherit_a_launcher_base_url(monkeypatch, tmp_path):
    monkeypatch.setenv("E2E_BASE_URL", "http://localhost:5555")
    child_env = _capture_server_env(monkeypatch, tmp_path, orchestrator.GearTestEnv())
    assert "E2E_BASE_URL" not in child_env


def test_start_server_keeps_an_explicit_base_url(monkeypatch, tmp_path):
    monkeypatch.setenv("E2E_BASE_URL", "http://localhost:5555")
    env = orchestrator.GearTestEnv(env={"E2E_BASE_URL": "http://explicit"})
    child_env = _capture_server_env(monkeypatch, tmp_path, env)
    assert child_env["E2E_BASE_URL"] == "http://explicit"
