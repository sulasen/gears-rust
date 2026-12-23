"""Policy Engine lifecycle: draft, active and superseded versions.

Covers ``cpt-cf-policy-engine-fr-lifecycle-states`` over the real HTTP API and
the SQLite store: activating a draft supersedes the previous active version,
and an active or superseded version is immutable.
"""
import httpx
import pytest

from .conftest import activate, create_bundle, create_draft, document, put_content


@pytest.mark.smoke
async def test_activating_a_draft_supersedes_the_previous_active_version(
    pe_url, tenant_a_headers
):
    """The first version becomes active, the second supersedes it; the bundle points at the second."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        bundle = await create_bundle(client, pe_url, tenant_a_headers)
        first = await create_draft(client, pe_url, tenant_a_headers, bundle["id"])
        assert first["state"] == "draft", first
        assert first["ordinal"] == 1, first
        resp = await put_content(
            client, pe_url, tenant_a_headers, bundle["id"], first["id"], [document()]
        )
        assert resp.status_code == 200, resp.text
        resp = await activate(
            client, pe_url, tenant_a_headers, bundle["id"], first["id"]
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["state"] == "active", resp.text
        assert resp.json()["activated_at"], resp.text

        second = await create_draft(client, pe_url, tenant_a_headers, bundle["id"])
        assert second["ordinal"] == 2, second
        resp = await put_content(
            client, pe_url, tenant_a_headers, bundle["id"], second["id"], [document()]
        )
        assert resp.status_code == 200, resp.text
        resp = await activate(
            client, pe_url, tenant_a_headers, bundle["id"], second["id"]
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["state"] == "active", resp.text

        resp = await client.get(
            f"{pe_url}/bundles/{bundle['id']}/versions/{first['id']}",
            headers=tenant_a_headers,
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["version"]["state"] == "superseded", resp.text

        resp = await client.get(
            f"{pe_url}/bundles/{bundle['id']}", headers=tenant_a_headers
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["active_version_id"] == second["id"], resp.text


async def test_an_active_version_is_immutable(pe_url, tenant_a_headers):
    """An active version cannot be deleted or have its content replaced; both are refused."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        bundle = await create_bundle(client, pe_url, tenant_a_headers)
        version = await create_draft(client, pe_url, tenant_a_headers, bundle["id"])
        resp = await put_content(
            client, pe_url, tenant_a_headers, bundle["id"], version["id"], [document()]
        )
        assert resp.status_code == 200, resp.text
        resp = await activate(
            client, pe_url, tenant_a_headers, bundle["id"], version["id"]
        )
        assert resp.status_code == 200, resp.text

        resp = await client.delete(
            f"{pe_url}/bundles/{bundle['id']}/versions/{version['id']}",
            headers=tenant_a_headers,
        )
        assert resp.status_code == 409, resp.text
        assert resp.json().get("error_code") == "VERSION_NOT_DRAFT", resp.text

        resp = await put_content(
            client, pe_url, tenant_a_headers, bundle["id"], version["id"], [document()]
        )
        assert resp.status_code == 409, resp.text
        assert resp.json().get("error_code") == "VERSION_NOT_DRAFT", resp.text
