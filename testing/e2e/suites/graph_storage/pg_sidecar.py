"""Graph-storage's PostgreSQL with pgvector, using the shared Docker lifecycle only.

Graph storage keeps its graph in PostgreSQL and its first migration runs
`CREATE EXTENSION vector`, so the suite cannot start on SQLite the way the
shared `make e2e-local` server does. The image is the one
`make openapi GEAR=graph-storage` starts (`OPENAPI_PG_IMAGE` in gears-rust.mk),
so the suite boots the gear on the same PostgreSQL major and pgvector build the
OpenAPI lane uses.
"""

from __future__ import annotations

import os
import subprocess
import uuid

from lib.sidecars import DOCKER_TIMEOUT, LABEL_KEY, RUN_ID, _DockerSidecar


class GraphPostgresSidecar(_DockerSidecar):
    """Disposable PostgreSQL + pgvector with TCP readiness and fail-fast SQL."""

    # Mirrors OPENAPI_PG_IMAGE / GEARS_TEST_PG_GRAPH_IMAGE; the env override lets
    # a CI version matrix move this lane without editing the file.
    DEFAULT_IMAGE = "pgvector/pgvector:0.8.7-pg18"
    IMAGE = os.environ.get("GEARS_TEST_PG_GRAPH_IMAGE", "").strip() or DEFAULT_IMAGE
    LABEL = f"{LABEL_KEY}=graph-storage-pg"
    CONTAINER_PORT = "5432/tcp"
    name = "graph-storage-postgres"
    DB_USER = "postgres"
    DB_PASSWORD = "graph"
    DB_NAME = "graph_storage"

    def __init__(self) -> None:
        # Each instance owns its cleanup namespace, even within one pytest process.
        super().__init__(label=f"{self.LABEL}-{uuid.uuid4().hex[:8]}-{RUN_ID}")

    def _env_args(self) -> list[str]:
        # The base lifecycle supplies -P; an explicit binding overrides it for 5432.
        return [
            "-p", "127.0.0.1::5432",
            "-e", f"POSTGRES_USER={self.DB_USER}",
            "-e", f"POSTGRES_PASSWORD={self.DB_PASSWORD}",
            "-e", f"POSTGRES_DB={self.DB_NAME}",
        ]

    def psql(self, sql: str, *, db: str = DB_NAME) -> str:
        """Execute as the sidecar admin, preserving per-statement autocommit."""
        if self.container_id is None:
            raise RuntimeError("GraphPostgresSidecar.start() has not run")
        result = subprocess.run(
            ["docker", "exec", "-i", "-e", f"PGPASSWORD={self.DB_PASSWORD}",
             "-e", "PGCONNECT_TIMEOUT=5", self.container_id,
             "psql", "-X", "-h", "127.0.0.1", "-p", "5432", "-U", self.DB_USER,
             "-d", db, "-A", "-t", "-v", "ON_ERROR_STOP=1", "-f", "-"],
            input=sql, capture_output=True, text=True, timeout=DOCKER_TIMEOUT, check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"PostgreSQL SQL failed (database={db}, exit={result.returncode})\n"
                f"stdout={result.stdout}\nstderr={result.stderr}"
            )
        return result.stdout.strip()

    def _probe(self) -> tuple[bool, str]:
        # TCP avoids the entrypoint's temporary Unix-socket-only init server.
        try:
            result = self.psql("SELECT 1")
            return result == "1", result
        except (RuntimeError, subprocess.SubprocessError, OSError) as exc:
            return False, str(exc)
