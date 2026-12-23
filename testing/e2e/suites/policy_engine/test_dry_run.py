"""Policy Engine publish dry runs: every check, nothing written.

Covers ``cpt-cf-policy-engine-fr-publish-dry-run``: ``dry_run=true`` answers
``204`` when the operation would succeed and writes nothing, for activation,
assignment and unassignment alike.
"""
import httpx
import pytest

from .conftest import (
    TENANT_A,
    activate_valid,
    create_bundle,
    create_draft,
    document,
    put_content,
)


@pytest.mark.smoke
async def test_activation_dry_run_leaves_the_draft_a_draft(pe_url, tenant_a_headers):
    """A passing activate dry run answers 204 and the version is still a draft."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        bundle = await create_bundle(client, pe_url, tenant_a_headers)
        version = await create_draft(client, pe_url, tenant_a_headers, bundle["id"])
        resp = await put_content(
            client, pe_url, tenant_a_headers, bundle["id"], version["id"], [document()]
        )
        assert resp.status_code == 200, resp.text

        resp = await client.post(
            f"{pe_url}/bundles/{bundle['id']}/versions/{version['id']}/activate",
            headers=tenant_a_headers,
            params={"dry_run": "true"},
        )
        assert resp.status_code == 204, resp.text

        resp = await client.get(
            f"{pe_url}/bundles/{bundle['id']}/versions/{version['id']}",
            headers=tenant_a_headers,
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["version"]["state"] == "draft", resp.text


async def test_assignment_dry_run_writes_no_assignment(pe_url, tenant_a_headers):
    """A passing assign dry run answers 204; the real assign still succeeds, so nothing was written."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        bundle_id, _ = await activate_valid(client, pe_url, tenant_a_headers)
        body = {"bundle_id": bundle_id, "tenant_id": TENANT_A}

        resp = await client.post(
            f"{pe_url}/assignments",
            headers=tenant_a_headers,
            params={"dry_run": "true"},
            json=body,
        )
        assert resp.status_code == 204, resp.text

        # Had the dry run written the assignment, this real call would be a
        # conflict (ASSIGNMENT_EXISTS); it succeeds, so nothing was written.
        resp = await client.post(
            f"{pe_url}/assignments", headers=tenant_a_headers, json=body
        )
        assert resp.status_code == 201, resp.text


async def test_unassign_dry_run_keeps_the_assignment(pe_url, tenant_a_headers):
    """A passing unassign dry run answers 204 and the assignment is still readable."""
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
            f"{pe_url}/assignments/{assignment_id}",
            headers=tenant_a_headers,
            params={"dry_run": "true"},
        )
        assert resp.status_code == 204, resp.text

        resp = await client.get(
            f"{pe_url}/assignments/{assignment_id}", headers=tenant_a_headers
        )
        assert resp.status_code == 200, resp.text
