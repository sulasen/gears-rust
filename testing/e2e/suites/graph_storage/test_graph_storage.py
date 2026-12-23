"""Graph Storage E2E surface: the gear boots beside PostgreSQL and answers its
REST contract for the routes this suite files under `under_test`.

What each test pins, and why it is enough for a gear whose storage is
PostgreSQL-only:

- The gear started and its store migrated: readiness answers, naming its
  components (`cpt-cf-graph-storage-fr-readiness`).
- The base ontology and a producer's node and edge types register through the
  same endpoint a producer uses, and read back from the catalogue
  (`cpt-cf-graph-storage-fr-type-registration`,
  `cpt-cf-graph-storage-fr-type-catalog`).
- One atomic batch inserts nodes and an edge, and the counts say so
  (`cpt-cf-graph-storage-fr-bulk-ingest`,
  `cpt-cf-graph-storage-fr-stable-identity`).
- The node read returns payload, bounded adjacency and the gear-assigned
  envelope, and the edge reads back by the key the adjacency handed out
  (`cpt-cf-graph-storage-fr-node-read`,
  `cpt-cf-graph-storage-fr-audit-envelope`).
- The revision advances when stored state changes and stays put when an
  identical re-ingest changes nothing (`cpt-cf-graph-storage-fr-revision-signal`).
- A soft delete tombstones the node, and the next read answers 404
  (`cpt-cf-graph-storage-fr-soft-delete`).
- Projection lists the node, lexical and vector search find it, and traversal
  and neighborhood expand from it (`cpt-cf-graph-storage-fr-tabular-projection`,
  `cpt-cf-graph-storage-fr-lexical-search`,
  `cpt-cf-graph-storage-fr-vector-search`,
  `cpt-cf-graph-storage-fr-graph-traversal`,
  `cpt-cf-graph-storage-fr-neighborhood-projection`).
- A node written by one tenant is invisible to another, and an anonymous caller
  is turned away (`cpt-cf-graph-storage-fr-tenant-isolation`,
  `cpt-cf-graph-storage-fr-access-control`).
- The REST surface answers its refusals as canonical problem documents
  (`cpt-cf-graph-storage-fr-rest-api`).

The suite registers the nine base-ontology schemas the gear embeds (read from
the SDK's `schemas/` directory, so a schema edit is picked up here too) plus one
producer node type and one producer edge type. A build that cannot start the
gear is red, not skipped — the suite's harness fails on `/readyz`.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import httpx
import pytest

from .conftest import SUBJECT_A, TENANT_A, TOKEN_A, TOKEN_B, is_problem

API = "/graph-storage/v1"

ROOT = Path(__file__).resolve().parents[4]
SCHEMA_DIR = ROOT / "gears" / "graph-storage" / "graph-storage-sdk" / "schemas"

# The nine base-ontology schemas, in the order the SDK registers them.
# `type.v1~` and `tenant.v1~` are authz resources, not ontology, and are
# deliberately absent.
BASE_SCHEMA_FILES = [
    "gts.cf.core.graph.node.v1~.schema.json",
    "gts.cf.core.graph.edge.v1~.schema.json",
    "gts.cf.core.graph.attribute.v1~.schema.json",
    "gts.cf.core.graph.node.v1~cf.core.graph.owned_node.v1~.schema.json",
    "gts.cf.core.graph.node.v1~cf.core.graph.reference_node.v1~.schema.json",
    "gts.cf.core.graph.node.v1~cf.core.graph.phantom_node.v1~.schema.json",
    "gts.cf.core.graph.edge.v1~cf.core.graph.static_edge.v1~.schema.json",
    "gts.cf.core.graph.edge.v1~cf.core.graph.analysis_edge.v1~.schema.json",
    "gts.cf.core.graph.attribute.v1~cf.core.graph.provenance.v1~.schema.json",
]

OWNED = "gts.cf.core.graph.node.v1~cf.core.graph.owned_node.v1~acme.gs._.thing.v1~"
OWNED_FAMILY = "gts.cf.core.graph.node.v1~cf.core.graph.owned_node.v1~"
LINK = "gts.cf.core.graph.edge.v1~cf.core.graph.static_edge.v1~acme.gs._.link.v1~"


def _unique(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


def _base_types() -> list[dict]:
    """The base ontology, keyed by the identifier its schema's `$id` names."""
    registrations = []
    for filename in BASE_SCHEMA_FILES:
        schema = json.loads((SCHEMA_DIR / filename).read_text(encoding="utf-8"))
        type_id = str(schema["$id"]).removeprefix("gts://")
        registrations.append({"type_id": type_id, "schema": schema})
    return registrations


def _producer_types() -> list[dict]:
    """One producer node type (searchable) and one producer edge type."""
    return [
        {
            "type_id": OWNED,
            "schema": {
                "$id": f"gts://{OWNED}",
                "$schema": "http://json-schema.org/draft-07/schema#",
                "x-gts-traits": {
                    "full_text_search": ["/name"],
                    "vector_search": ["/payload/summary"],
                },
                "type": "object",
                "allOf": [{"$ref": f"gts://{OWNED_FAMILY}"}],
            },
        },
        {
            "type_id": LINK,
            "schema": {
                "$id": f"gts://{LINK}",
                "$schema": "http://json-schema.org/draft-07/schema#",
                "type": "object",
                "allOf": [
                    {"$ref": "gts://gts.cf.core.graph.edge.v1~cf.core.graph.static_edge.v1~"}
                ],
            },
        },
    ]


@pytest.fixture(scope="session", autouse=True)
def ontology(graph_url, _require_dedicated_binary) -> None:
    """Register the base ontology and the producer types once per session."""
    types = _base_types() + _producer_types()
    with httpx.Client(
        base_url=graph_url,
        headers={"Authorization": f"Bearer {TOKEN_A}"},
        timeout=60.0,
    ) as client:
        resp = client.post("/types", json={"types": types})
    assert resp.status_code == 200, resp.text
    registered = resp.json()
    assert isinstance(registered, list), resp.text
    assert len(registered) == len(types), resp.text


async def _ingest(client: httpx.AsyncClient, *, nodes: list[dict], edges: list[dict] | None = None) -> dict:
    resp = await client.post(f"{API}/ingest", json={"nodes": nodes, "edges": edges or []})
    assert resp.status_code == 200, resp.text
    return resp.json()


# ── Readiness ─────────────────────────────────────────────────────────────

class TestReadiness:
    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_readiness_answers_without_a_caller(self, client_for):
        async with client_for(None) as client:
            resp = await client.get(f"{API}/health/ready")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert "ready" in body
        components = body["components"]
        assert isinstance(components, list) and components, body
        # A component names itself and its state; the states are a closed set.
        for component in components:
            assert component["component"], body
            assert component["state"] in {"healthy", "degraded", "unhealthy", "not_implemented"}, body


# ── Ontology ──────────────────────────────────────────────────────────────

class TestOntology:
    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_the_registered_types_are_listed(self, client_for, ontology):
        async with client_for(TOKEN_A) as client:
            resp = await client.get(f"{API}/types")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        ids = {row["type_id"] for row in body["items"]}
        assert OWNED in ids and LINK in ids, body

    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_one_type_reads_back_by_identifier(self, client_for, ontology):
        async with client_for(TOKEN_A) as client:
            resp = await client.get(f"{API}/types/{OWNED}")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["type_id"] == OWNED, body
        assert body["effective_traits"]["family"] == "owned", body
        assert body["effective_traits"]["full_text_search"] == ["/name"], body


# ── Ingest and reads ──────────────────────────────────────────────────────

class TestIngestAndRead:
    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_an_ingested_batch_reads_back_with_its_envelope(self, client_for, ontology):
        src, dst = _unique("node-a"), _unique("node-b")
        async with client_for(TOKEN_A) as client:
            result = await _ingest(
                client,
                nodes=[
                    {"node_key": src, "type_id": OWNED, "name": "findable alpha",
                     "payload": {"summary": "first summary"}},
                    {"node_key": dst, "type_id": OWNED, "name": "findable beta",
                     "payload": {"summary": "second summary"}},
                ],
                edges=[{"type_id": LINK, "src_node_key": src, "dst_node_key": dst}],
            )
            assert result["counts"]["nodes_inserted"] == 2, result
            assert result["counts"]["edges_inserted"] == 1, result

            node = await client.get(f"{API}/nodes/{src}")
            assert node.status_code == 200, node.text
            body = node.json()
            assert body["node_key"] == src, body
            assert body["type_id"] == OWNED, body
            assert len(body["adjacency"]) == 1, body
            envelope = body["envelope"]
            assert envelope["key"] == src, body
            assert envelope["tenant_id"] == TENANT_A, body
            assert envelope["graph_revision"]["revision"] > 0, body
            assert envelope["created_by"]["subject_id"] == SUBJECT_A, body

            edge_key = body["adjacency"][0]["edge_key"]
            edge = await client.get(f"{API}/edges/{edge_key}")
            assert edge.status_code == 200, edge.text
            edge_body = edge.json()
            assert edge_body["src"] == src and edge_body["dst"] == dst, edge_body
            assert edge_body["envelope"]["key"] == edge_key, edge_body

    @pytest.mark.asyncio
    async def test_a_missing_node_is_a_problem_document(self, client_for, ontology):
        async with client_for(TOKEN_A) as client:
            resp = await client.get(f"{API}/nodes/{_unique('absent')}")
        assert resp.status_code == 404, resp.text
        assert is_problem(resp.json(), 404), resp.text


# ── Revision ──────────────────────────────────────────────────────────────

class TestRevision:
    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_the_revision_moves_on_change_and_holds_on_a_no_op(self, client_for, ontology):
        key = _unique("revision")
        spec = {"node_key": key, "type_id": OWNED, "name": "revision marker"}
        async with client_for(TOKEN_A) as client:
            before = (await client.get(f"{API}/revision")).json()["revision"]
            await _ingest(client, nodes=[spec])
            after_first = (await client.get(f"{API}/revision")).json()["revision"]
            assert after_first > before, (before, after_first)

            # An identical re-ingest replaces nothing, so nothing changed.
            again = await _ingest(client, nodes=[spec])
            assert again["counts"]["nodes_unchanged"] == 1, again
            after_second = (await client.get(f"{API}/revision")).json()["revision"]
            assert after_second == after_first, (after_first, after_second)


# ── Soft delete ───────────────────────────────────────────────────────────

class TestSoftDelete:
    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_a_soft_deleted_node_is_gone_from_reads(self, client_for, ontology):
        key = _unique("deleted")
        async with client_for(TOKEN_A) as client:
            await _ingest(client, nodes=[{"node_key": key, "type_id": OWNED, "name": "to delete"}])
            deleted = await client.delete(f"{API}/nodes/{key}")
            assert deleted.status_code == 200, deleted.text
            assert deleted.json()["tombstoned_nodes"] == 1, deleted.text

            read = await client.get(f"{API}/nodes/{key}")
            assert read.status_code == 404, read.text


# ── Projection, search, traversal ─────────────────────────────────────────

class TestProjection:
    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_projection_lists_and_counts_the_nodes(self, client_for, ontology):
        key = _unique("projected")
        async with client_for(TOKEN_A) as client:
            await _ingest(client, nodes=[{"node_key": key, "type_id": OWNED, "name": "projected row"}])
            page = await client.get(f"{API}/nodes", params={"type_pattern": OWNED, "limit": 200})
            assert page.status_code == 200, page.text
            keys = {row["node_key"] for row in page.json()["items"]}
            assert key in keys, page.text

            count = await client.get(f"{API}/nodes:count", params={"type_pattern": OWNED})
            assert count.status_code == 200, count.text
            counted = count.json()
            assert counted["count"] >= 1, counted
            assert counted["capped"] is False, counted


class TestSearch:
    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_lexical_search_finds_a_node_by_name(self, client_for, ontology):
        key = _unique("lexical")
        needle = f"lexicalneedle{uuid.uuid4().hex[:10]}"
        async with client_for(TOKEN_A) as client:
            await _ingest(client, nodes=[{"node_key": key, "type_id": OWNED, "name": needle}])
            resp = await client.post(
                f"{API}/search",
                json={"mode": "lexical", "query": needle, "limit": 10},
            )
            assert resp.status_code == 200, resp.text
            hits = {hit["node_key"] for hit in resp.json()["hits"]}
            assert key in hits, resp.text

    @pytest.mark.asyncio
    async def test_vector_search_finds_a_node_by_its_embedded_text(self, client_for, ontology):
        # The embedding input is composed as "<name> <summary>"; querying with
        # exactly that text is a distance-zero match under the fake provider.
        key = _unique("vector")
        name = "vector probe"
        summary = f"semantic needle {uuid.uuid4().hex[:10]}"
        composed = f"{name} {summary}"
        async with client_for(TOKEN_A) as client:
            await _ingest(
                client,
                nodes=[{"node_key": key, "type_id": OWNED, "name": name, "payload": {"summary": summary}}],
            )
            resp = await client.post(
                f"{API}/search",
                json={"mode": "vector", "query": composed, "limit": 10},
            )
            assert resp.status_code == 200, resp.text
            hits = {hit["node_key"] for hit in resp.json()["hits"]}
            assert key in hits, resp.text


class TestTraversal:
    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_traversal_expands_from_a_seed(self, client_for, ontology):
        src, dst = _unique("walk-a"), _unique("walk-b")
        async with client_for(TOKEN_A) as client:
            await _ingest(
                client,
                nodes=[
                    {"node_key": src, "type_id": OWNED, "name": "walk source"},
                    {"node_key": dst, "type_id": OWNED, "name": "walk target"},
                ],
                edges=[{"type_id": LINK, "src_node_key": src, "dst_node_key": dst}],
            )
            resp = await client.post(f"{API}/graph/traverse", json={"seeds": [src], "depth": 1})
            assert resp.status_code == 200, resp.text
            body = resp.json()
            reached = {node["node_key"] for node in body["nodes"]}
            assert {src, dst} <= reached, body
            assert body["seeds"] == [src], body
            assert body["revision"]["revision"] > 0, body

    @pytest.mark.asyncio
    async def test_neighborhood_projects_around_a_root(self, client_for, ontology):
        src, dst = _unique("hood-a"), _unique("hood-b")
        async with client_for(TOKEN_A) as client:
            await _ingest(
                client,
                nodes=[
                    {"node_key": src, "type_id": OWNED, "name": "hood root"},
                    {"node_key": dst, "type_id": OWNED, "name": "hood leaf"},
                ],
                edges=[{"type_id": LINK, "src_node_key": src, "dst_node_key": dst}],
            )
            resp = await client.post(f"{API}/graph/neighborhood", json={"root": src, "depth": 1})
            assert resp.status_code == 200, resp.text
            body = resp.json()
            reached = {node["node_key"] for node in body["nodes"]}
            assert src in reached and dst in reached, body


# ── Tenancy and access control ────────────────────────────────────────────

class TestTenancyAndAccess:
    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_another_tenant_cannot_read_the_node(self, client_for, ontology):
        key = _unique("tenant")
        async with client_for(TOKEN_A) as client:
            await _ingest(client, nodes=[{"node_key": key, "type_id": OWNED, "name": "tenant a only"}])
        async with client_for(TOKEN_B) as client:
            resp = await client.get(f"{API}/nodes/{key}")
        # A row outside the caller's scope is indistinguishable from one that
        # does not exist.
        assert resp.status_code == 404, resp.text
        assert is_problem(resp.json(), 404), resp.text

    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_an_anonymous_caller_is_turned_away(self, client_for, ontology):
        async with client_for(None) as client:
            resp = await client.get(f"{API}/nodes/{_unique('anon')}")
        assert resp.status_code == 401, resp.text
