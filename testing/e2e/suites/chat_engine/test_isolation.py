"""Chat Engine E2E: tenant isolation (``cpt-cf-chat-engine-nfr-authentication``).

The PDP scopes every read/delete to the caller's tenant, so a principal in
another tenant sees a session as absent (404, not 403 — existence is hidden).
"""
from .helpers import assert_problem


async def test_another_tenant_cannot_read_a_session(
    client, sessions_url, tenant_b_headers, create_session
):
    session = await create_session()

    resp = await client.get(
        f"{sessions_url}/{session['session_id']}", headers=tenant_b_headers
    )

    assert_problem(resp, 404, "not_found")


async def test_another_tenant_cannot_delete_a_session(
    client, sessions_url, auth_headers, tenant_b_headers, create_session
):
    session = await create_session()
    url = f"{sessions_url}/{session['session_id']}"

    resp = await client.delete(url, headers=tenant_b_headers)
    assert_problem(resp, 404, "not_found")

    # The denial left the owning tenant's session untouched.
    still_there = await client.get(url, headers=auth_headers)
    assert still_there.status_code == 200, still_there.text
    assert still_there.json()["session_id"] == session["session_id"]
