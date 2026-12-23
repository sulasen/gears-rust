"""Chat Engine E2E: read paths and the anonymous API reference.

A new session has no messages, so ``GET .../messages`` must return an empty
envelope (``cpt-cf-chat-engine-nfr-data-integrity``). The gear-scoped OpenAPI
document and reference page are anonymous by design and must stay reachable
without a bearer token.
"""
import pytest


async def test_message_list_of_a_new_session_is_empty(
    client, sessions_url, auth_headers, create_session
):
    session = await create_session()

    resp = await client.get(
        f"{sessions_url}/{session['session_id']}/messages", headers=auth_headers
    )

    assert resp.status_code == 200, resp.text
    assert resp.json() == {"items": []}


@pytest.mark.smoke
async def test_gear_openapi_is_anonymous_and_lists_sessions(client, base_url):
    resp = await client.get(f"{base_url}/chat-engine/v1/openapi")

    assert resp.status_code == 200, resp.text
    document = resp.json()
    assert "/chat-engine/v1/sessions" in document["paths"]


async def test_docs_page_is_anonymous(client, base_url):
    resp = await client.get(f"{base_url}/chat-engine/v1/docs")

    assert resp.status_code == 200, resp.text
    assert resp.headers.get("content-type", "").startswith("text/html")
