"""Policy Engine content validation: validate and activate apply the same checks.

Covers ``cpt-cf-policy-engine-fr-content-validation``: an invalid draft is
refused with a finding against the document that caused it, and validation
never changes the version's state.
"""
import httpx
import pytest

from .conftest import (
    NO_ENTRYPOINT_CONTENT,
    SYNTAX_ERROR_CONTENT,
    create_bundle,
    create_draft,
    document,
    put_content,
)


async def _draft_with(client, pe_url, headers, documents):
    """Create a bundle and a draft whose content is ``documents``."""
    bundle = await create_bundle(client, pe_url, headers)
    version = await create_draft(client, pe_url, headers, bundle["id"])
    resp = await put_content(
        client, pe_url, headers, bundle["id"], version["id"], documents
    )
    assert resp.status_code == 200, resp.text
    return bundle, version


@pytest.mark.smoke
async def test_validate_and_activate_refuse_a_document_without_deny(
    pe_url, tenant_a_headers
):
    """A document that defines no `deny` rule fails validation and activation alike."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        bundle, version = await _draft_with(
            client,
            pe_url,
            tenant_a_headers,
            [document(content=NO_ENTRYPOINT_CONTENT)],
        )

        resp = await client.post(
            f"{pe_url}/bundles/{bundle['id']}/versions/{version['id']}/validate",
            headers=tenant_a_headers,
        )
        assert resp.status_code == 400, resp.text
        assert resp.json().get("error_code") == "VALIDATION_FAILED", resp.text
        assert "ENTRYPOINT_MISSING" in resp.text, resp.text

        # Validation wrote nothing: the version is still a draft.
        resp = await client.get(
            f"{pe_url}/bundles/{bundle['id']}/versions/{version['id']}",
            headers=tenant_a_headers,
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["version"]["state"] == "draft", resp.text

        resp = await client.post(
            f"{pe_url}/bundles/{bundle['id']}/versions/{version['id']}/activate",
            headers=tenant_a_headers,
        )
        assert resp.status_code == 400, resp.text
        assert resp.json().get("error_code") == "VALIDATION_FAILED", resp.text
        assert "ENTRYPOINT_MISSING" in resp.text, resp.text

        resp = await client.get(
            f"{pe_url}/bundles/{bundle['id']}/versions/{version['id']}",
            headers=tenant_a_headers,
        )
        assert resp.json()["version"]["state"] == "draft", resp.text


async def test_a_document_without_resource_types_is_refused(pe_url, tenant_a_headers):
    """A document that applies to no resource type is refused with `RESOURCE_TYPES_EMPTY`."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        bundle, version = await _draft_with(
            client, pe_url, tenant_a_headers, [document(resource_types=[])]
        )
        resp = await client.post(
            f"{pe_url}/bundles/{bundle['id']}/versions/{version['id']}/validate",
            headers=tenant_a_headers,
        )
        assert resp.status_code == 400, resp.text
        assert resp.json().get("error_code") == "VALIDATION_FAILED", resp.text
        assert "RESOURCE_TYPES_EMPTY" in resp.text, resp.text


async def test_a_syntax_error_is_reported_against_its_document(pe_url, tenant_a_headers):
    """A document that does not compile is refused with `SYNTAX_ERROR`."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        bundle, version = await _draft_with(
            client,
            pe_url,
            tenant_a_headers,
            [document(content=SYNTAX_ERROR_CONTENT)],
        )
        resp = await client.post(
            f"{pe_url}/bundles/{bundle['id']}/versions/{version['id']}/validate",
            headers=tenant_a_headers,
        )
        assert resp.status_code == 400, resp.text
        assert resp.json().get("error_code") == "VALIDATION_FAILED", resp.text
        assert "SYNTAX_ERROR" in resp.text, resp.text
