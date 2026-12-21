"""Construct E2E surface: the gear boots beside graph storage and answers its
REST contract for the routes this suite files under `under_test`.

What each test pins, and why it is enough for a suite whose gear is still being
built feature by feature:

- The gear started: its migrations ran, it resolved the graph-storage client,
  and its routes answer — otherwise nothing below gets a status but 500/503.
- The subject's own settings read the tenant default and change from the next
  request (`cpt-cf-construct-fr-settings`).
- The owner-only routes refuse another subject, and the gateway turns away an
  anonymous caller (`cpt-cf-construct-fr-access-control`).
- The profile read and the subject's own facts page answer a subject with no
  facts yet without inventing one (`cpt-cf-construct-fr-profile-read`,
  `cpt-cf-construct-fr-subject-access`).
- Record intake refuses a record that breaks the envelope, naming the type, the
  place in the record and the rule, and changes nothing
  (`cpt-cf-construct-fr-record-intake`).
- The REST surface answers those refusals as canonical problem documents
  (`cpt-cf-construct-interface-rest-api`).

The suite declares no model and no profile facts: intake refusals are the part
of intake a deployment without a planner can show, and a subject with no facts
is the profile the profile reader is expected to serve. A build that cannot
start the gear is red, not skipped — the suite's harness fails on `/readyz`.
"""

from __future__ import annotations

import uuid

import httpx
import pytest

from .conftest import SUBJECT_A, SUBJECT_B, TENANT_A, TOKEN_A, TOKEN_B, is_problem


def settings_path(subject_id: str) -> str:
    return f"/construct/v1/subjects/{subject_id}/settings"


def profile_path(subject_id: str) -> str:
    return f"/construct/v1/subjects/{subject_id}/profile"


def facts_path(subject_id: str) -> str:
    return f"/construct/v1/subjects/{subject_id}/facts"


def record_path() -> str:
    return "/construct/v1/records"


class TestSubjectSettings:
    """The subject's own personalization setting."""

    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_the_owner_reads_the_tenant_default(self, client_for):
        # The subject has stored no settings, so the read answers the tenant's
        # personalization default (on) with no erasure under way.
        async with client_for(TOKEN_A) as client:
            resp = await client.get(settings_path(SUBJECT_A))
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["subject_id"] == SUBJECT_A
        assert body["personalization_enabled"] is True
        assert body["erasure_in_progress"] is False

    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_a_change_applies_from_the_next_request(self, client_for):
        # Tenant B's subject, so tenant A's default read above stays pristine.
        async with client_for(TOKEN_B) as client:
            try:
                changed = await client.put(
                    settings_path(SUBJECT_B),
                    json={"personalization_enabled": False},
                )
                assert changed.status_code == 200, changed.text
                assert changed.json()["personalization_enabled"] is False

                read_back = await client.get(settings_path(SUBJECT_B))
                assert read_back.status_code == 200, read_back.text
                assert read_back.json()["personalization_enabled"] is False
            finally:
                restored = await client.put(
                    settings_path(SUBJECT_B),
                    json={"personalization_enabled": True},
                )
        assert restored.status_code == 200, restored.text
        assert restored.json()["personalization_enabled"] is True


class TestAccessControl:
    """Owner-only routes and the platform's own gate."""

    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_another_subjects_settings_are_refused(self, client_for):
        # Subject B is another subject (and in another tenant): the read names
        # no data of theirs, only the refusal.
        async with client_for(TOKEN_A) as client:
            resp = await client.get(settings_path(SUBJECT_B))
        assert resp.status_code == 403, resp.text
        body = resp.json()
        assert is_problem(body, 403), body
        assert body.get("context", {}).get("reason") == "ACCESS_DENIED", body

    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_an_anonymous_caller_is_turned_away(self, client_for):
        async with client_for(None) as client:
            resp = await client.get(settings_path(SUBJECT_A))
        assert resp.status_code == 401, resp.text

    @pytest.mark.asyncio
    async def test_another_subjects_facts_are_absent_not_refused(self, client_for):
        # The subject's view is owner-only, and it does not confirm that
        # another subject exists: the answer is a 404, as for a missing one.
        async with client_for(TOKEN_A) as client:
            resp = await client.get(facts_path(SUBJECT_B))
        assert resp.status_code == 404, resp.text
        assert is_problem(resp.json(), 404), resp.text


class TestEmptyProfile:
    """A subject Construct stores no facts for yet."""

    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_the_profile_read_answers_an_empty_profile(self, client_for):
        async with client_for(TOKEN_A) as client:
            resp = await client.get(profile_path(SUBJECT_A))
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["subject_id"] == SUBJECT_A
        # A category with no facts is not listed, so a subject with no facts
        # has no categories at all.
        assert body["categories"] == []

    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_the_owner_reads_an_empty_facts_page(self, client_for):
        async with client_for(TOKEN_A) as client:
            resp = await client.get(facts_path(SUBJECT_A))
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["items"] == []
        assert "limit" in body["page_info"], body


class TestRecordIntake:
    """The refusals of one record per request."""

    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_a_record_with_an_id_is_refused_naming_the_place(self, client_for):
        record = {
            "id": "gts.cf.connectors.core.record.v1~cf.e2e.construct.never.v1~e2e.construct.record.v1",
            "type": "gts.cf.connectors.core.record.v1~cf.e2e.construct.never.v1~",
            "provenance": "e2e-construct/thread-1/message-1",
            "version": "v1",
            "observed_at": "2026-12-21T00:00:00Z",
            "subject_id": SUBJECT_A,
            "payload": {},
        }
        async with client_for(TOKEN_A) as client:
            resp = await client.post(
                record_path(),
                params={"tenant": TENANT_A},
                json=record,
            )
        assert resp.status_code == 422, resp.text
        body = resp.json()
        assert is_problem(body, 422), body
        violation = body["context"]["field_violations"][0]
        assert violation["field"] == "/id", body
        assert violation["reason"] == "ID_IN_PUSH", body

    @pytest.mark.smoke
    @pytest.mark.asyncio
    async def test_a_record_of_an_unregistered_type_is_refused(self, client_for):
        type_id = f"gts.cf.connectors.core.record.v1~cf.e2e.construct.never{uuid.uuid4().hex[:8]}.v1~"
        record = {
            "type": type_id,
            "provenance": "e2e-construct/thread-1/message-2",
            "version": "v1",
            "observed_at": "2026-12-21T00:00:00Z",
            "subject_id": SUBJECT_A,
            "payload": {},
        }
        async with client_for(TOKEN_A) as client:
            resp = await client.post(
                record_path(),
                params={"tenant": TENANT_A},
                json=record,
            )
        assert resp.status_code == 422, resp.text
        body = resp.json()
        assert is_problem(body, 422), body
        violation = body["context"]["field_violations"][0]
        assert violation["field"] == "/type", body
        assert violation["reason"] == "UNKNOWN_TYPE", body
        # The refusal names the type and never invents a place inside a
        # payload it could not check.
        assert type_id in resp.text, body

    @pytest.mark.asyncio
    async def test_a_record_without_a_tenant_is_refused_before_intake(self, client_for):
        async with client_for(TOKEN_A) as client:
            resp = await client.post(record_path(), json={"type": "x"})
        assert resp.status_code == 400, resp.text
