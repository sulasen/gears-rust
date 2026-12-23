"""Chat Engine E2E: session lifecycle over the REST surface.

Covers ``cpt-cf-chat-engine-fr-create-session`` and the delete family
(``...-fr-delete-session`` / ``...-fr-soft-delete-session`` /
``...-fr-hard-delete-session``), plus the NFRs the same requests exercise:
identity comes from the bearer token (``-nfr-authentication``), a created
session is readable afterwards (``-nfr-data-persistence``), and a hard delete
removes it (``-nfr-data-integrity``).
"""
import uuid

import pytest

from .conftest import TENANT_A_ID, USER_A_ID
from .helpers import assert_problem


@pytest.mark.smoke
async def test_create_session_returns_201_and_stamps_owner_from_the_token(
    create_session,
):
    session = await create_session(metadata={"topic": "e2e"})

    assert uuid.UUID(session["session_id"])
    # tenant_id / user_id are derived from the token, never the body.
    assert session["tenant_id"] == TENANT_A_ID
    assert session["user_id"] == USER_A_ID
    assert session["lifecycle_state"] == "active"
    assert session["metadata"] == {"topic": "e2e"}
    assert "T" in session["created_at"]


async def test_get_session_returns_the_created_row(
    client, sessions_url, auth_headers, create_session
):
    session = await create_session()

    resp = await client.get(f"{sessions_url}/{session['session_id']}", headers=auth_headers)

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["session_id"] == session["session_id"]
    assert body["tenant_id"] == TENANT_A_ID
    assert body["lifecycle_state"] == "active"


async def test_create_rejects_a_client_supplied_tenant_id(
    client, sessions_url, auth_headers
):
    resp = await client.post(
        sessions_url, headers=auth_headers, json={"tenant_id": TENANT_A_ID}
    )

    assert_problem(resp, 400, "invalid_argument")


async def test_create_rejects_a_client_supplied_user_id(
    client, sessions_url, auth_headers
):
    resp = await client.post(
        sessions_url, headers=auth_headers, json={"user_id": USER_A_ID}
    )

    assert_problem(resp, 400, "invalid_argument")


async def test_create_against_an_unknown_session_type_is_not_found(
    client, sessions_url, auth_headers
):
    resp = await client.post(
        sessions_url,
        headers=auth_headers,
        json={"session_type_id": str(uuid.uuid4())},
    )

    assert_problem(resp, 404, "not_found")


async def test_get_unknown_session_is_not_found(client, sessions_url, auth_headers):
    resp = await client.get(f"{sessions_url}/{uuid.uuid4()}", headers=auth_headers)

    assert_problem(resp, 404, "not_found")


async def test_get_session_without_a_token_is_unauthenticated(
    client, sessions_url
):
    resp = await client.get(f"{sessions_url}/{uuid.uuid4()}")

    assert resp.status_code == 401, resp.text


async def test_soft_delete_marks_the_session_soft_deleted(
    client, sessions_url, auth_headers, create_session
):
    session = await create_session()

    resp = await client.delete(
        f"{sessions_url}/{session['session_id']}", headers=auth_headers
    )

    assert resp.status_code == 200, resp.text
    assert resp.json()["lifecycle_state"] == "soft_deleted"


async def test_second_soft_delete_is_a_conflict(
    client, sessions_url, auth_headers, create_session
):
    session = await create_session()
    url = f"{sessions_url}/{session['session_id']}"
    first = await client.delete(url, headers=auth_headers)
    assert first.status_code == 200, first.text

    resp = await client.delete(url, headers=auth_headers)

    # soft_deleted -> soft_deleted is not a legal transition.
    assert_problem(resp, 409, "already_exists")


async def test_hard_delete_returns_204_and_the_session_is_gone(
    client, sessions_url, auth_headers, create_session
):
    session = await create_session()
    url = f"{sessions_url}/{session['session_id']}"

    resp = await client.delete(url, headers=auth_headers, params={"hard": "true"})

    assert resp.status_code == 204, resp.text
    gone = await client.get(url, headers=auth_headers)
    assert_problem(gone, 404, "not_found")


async def test_soft_then_hard_delete_reaches_a_hard_deleted_session(
    client, sessions_url, auth_headers, create_session
):
    session = await create_session()
    url = f"{sessions_url}/{session['session_id']}"

    soft = await client.delete(url, headers=auth_headers)
    assert soft.status_code == 200, soft.text
    assert soft.json()["lifecycle_state"] == "soft_deleted"

    hard = await client.delete(url, headers=auth_headers, params={"hard": "true"})
    assert hard.status_code == 204, hard.text

    gone = await client.get(url, headers=auth_headers)
    assert_problem(gone, 404, "not_found")


async def test_delete_unknown_session_is_not_found(client, sessions_url, auth_headers):
    resp = await client.delete(f"{sessions_url}/{uuid.uuid4()}", headers=auth_headers)

    assert_problem(resp, 404, "not_found")
