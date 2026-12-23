"""Policy Engine retry-safe management: repeats are conflicts or no-ops.

Covers ``cpt-cf-policy-engine-fr-retry-safe-management``: a second open draft
and a duplicate bundle name are conflicts, while re-activating an active
version and unassigning a missing assignment succeed without effect.
"""
import httpx
import pytest

from .conftest import (
    TENANT_A,
    activate,
    activate_valid,
    create_bundle,
    create_draft,
    document,
    put_content,
)


@pytest.mark.smoke
async def test_a_second_open_draft_is_a_conflict(pe_url, tenant_a_headers):
    """The same bundle cannot hold two drafts; the second create is refused."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        bundle = await create_bundle(client, pe_url, tenant_a_headers)
        assert (await create_draft(client, pe_url, tenant_a_headers, bundle["id"]))[
            "state"
        ] == "draft"
        resp = await client.post(
            f"{pe_url}/bundles/{bundle['id']}/versions", headers=tenant_a_headers
        )
        assert resp.status_code == 409, resp.text
        assert resp.json().get("error_code") == "DRAFT_EXISTS", resp.text


async def test_a_duplicate_bundle_name_in_the_same_tenant_is_a_conflict(
    pe_url, tenant_a_headers
):
    """Two bundles cannot share a name within one owning tenant."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        first = await create_bundle(client, pe_url, tenant_a_headers)
        resp = await client.post(
            f"{pe_url}/bundles",
            headers=tenant_a_headers,
            json={"name": first["name"]},
        )
        assert resp.status_code == 409, resp.text
        assert resp.json().get("error_code") == "BUNDLE_NAME_TAKEN", resp.text


async def test_activating_an_active_version_is_a_no_op(pe_url, tenant_a_headers):
    """Activating the already-active version succeeds and returns the same version."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        bundle = await create_bundle(client, pe_url, tenant_a_headers)
        version = await create_draft(client, pe_url, tenant_a_headers, bundle["id"])
        resp = await put_content(
            client, pe_url, tenant_a_headers, bundle["id"], version["id"], [document()]
        )
        assert resp.status_code == 200, resp.text
        first = await activate(
            client, pe_url, tenant_a_headers, bundle["id"], version["id"]
        )
        assert first.status_code == 200, first.text
        again = await activate(
            client, pe_url, tenant_a_headers, bundle["id"], version["id"]
        )
        assert again.status_code == 200, again.text
        assert again.json()["state"] == "active", again.text
        assert again.json()["id"] == first.json()["id"], again.text


async def test_unassigning_a_missing_assignment_succeeds(pe_url, tenant_a_headers):
    """Repeating an unassign succeeds; the first call actually withdraws the assignment."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        bundle_id, _ = await activate_valid(client, pe_url, tenant_a_headers)

        resp = await client.post(
            f"{pe_url}/assignments",
            headers=tenant_a_headers,
            json={"bundle_id": bundle_id, "tenant_id": TENANT_A},
        )
        assert resp.status_code == 201, resp.text
        assignment_id = resp.json()["id"]

        resp = await client.delete(
            f"{pe_url}/assignments/{assignment_id}", headers=tenant_a_headers
        )
        assert resp.status_code == 204, resp.text

        # The second unassign is the retry of the first: it succeeds, changing nothing.
        resp = await client.delete(
            f"{pe_url}/assignments/{assignment_id}", headers=tenant_a_headers
        )
        assert resp.status_code == 204, resp.text
