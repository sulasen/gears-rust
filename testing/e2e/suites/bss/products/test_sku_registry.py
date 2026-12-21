"""The bss-products SKU registry over HTTP, as its PRD states it.

Covered here, on a running ``cf-gears-server``:

- a SKU is an independent tenant-scoped definition with a per-tenant unique code
  and name, and another tenant cannot read it (``fr-sku-define``,
  ``nfr-tenant-isolation``);
- a draft edit asserts the revision it read (``If-Match``), so a save without it
  or at a stale one is refused (``fr-sku-define``);
- publication is an approval unit: the submitter — also the SKU's creator —
  cannot approve it, an independent reviewer can, and the publish appends
  version 1 with a dated read (``fr-sku-lifecycle``, ``fr-sku-versions``,
  ``fr-approval-units``);
- a usage SKU cannot publish without a meter (``fr-sku-metering``);
- a flat category cannot be retired while a live SKU names it
  (``fr-category-flat``).

Every test generates its own codes, so reruns and the shared-server matrix never
collide on the registry's uniqueness.
"""

import datetime
import uuid

import pytest

from .conftest import PRODUCTS, new_sku, problem_code, violations

# The publish flow makes several calls (submit, two votes, three reads); the
# repository default of 10s per test is tight for it on a cold server.
pytestmark = pytest.mark.timeout(30)

SKUS = f"{PRODUCTS}/skus"
CATEGORIES = f"{PRODUCTS}/categories"


def _create(api, **overrides):
    """Create a draft SKU; return ``(body, sku, etag)``."""
    body = new_sku(**overrides)
    r = api.post(SKUS, json=body)
    assert r.status_code == 201, r.text
    return body, r.json(), r.headers.get("etag")


def _set_default_quorum(api, quorum: int) -> dict:
    """Set tenant A's default approval quorum at the policy it read (P-D-205).

    The shared server carries one tenant A for every suite, and the pricebook
    suite sets quorum 0, so this suite states the quorum its publish test needs
    rather than inheriting whatever ran before it.
    """
    r = api.get(f"{PRODUCTS}/approval-policy")
    assert r.status_code == 200, r.text
    etag = r.headers.get("etag")
    assert etag, "the approval policy read carries its ETag"
    r = api.put(
        f"{PRODUCTS}/approval-policy",
        json={"quorum": quorum},
        headers={"If-Match": etag},
    )
    assert r.status_code == 200, r.text
    assert r.json()["default_quorum"] == quorum
    return r.json()


def test_create_reads_back_and_identity_is_unique_per_tenant(api, tenant_b, anonymous):
    """AC #1: a draft SKU reads back, and code and name are unique per tenant."""
    body, sku, etag = _create(api)

    assert sku["lifecycle"] == "draft"
    assert sku["type"] == "recurring"
    assert sku["code"] == body["code"]
    assert sku["name"] == body["name"]
    assert sku["gl_code"] == body["gl_code"]
    assert sku["published_version"] == 0

    url = f"{SKUS}/{sku['id']}"
    r = api.get(url)
    assert r.status_code == 200, r.text
    assert r.headers.get("etag") == etag
    # The same row: the fields a write answer and a read answer both carry.
    # (`created_by_name` is a read-side resolution of the actor through Account
    # Management, so it is not part of this comparison.)
    same = (
        "id",
        "tenant_id",
        "code",
        "name",
        "type",
        "lifecycle",
        "revision",
        "published_version",
        "gl_code",
        "tax_category",
    )
    assert {key: r.json()["sku"][key] for key in same} == {key: sku[key] for key in same}

    # The gate first: no bearer token is 401, never a read.
    assert anonymous.get(url).status_code == 401

    # Another tenant does not hold it, and the answer leaks no existence.
    assert tenant_b.get(url).status_code == 404

    r = api.post(SKUS, json={**new_sku(), "code": body["code"]})
    assert r.status_code == 409, r.text
    assert problem_code(r.json()) == "SKU_CODE_TAKEN"

    r = api.post(SKUS, json={**new_sku(), "name": body["name"]})
    assert r.status_code == 409, r.text
    assert problem_code(r.json()) == "SKU_NAME_TAKEN"


def test_draft_edit_asserts_the_revision_it_read(api):
    """A draft save is conditional: no ``If-Match`` and a stale one are refused."""
    _body, sku, etag = _create(api)
    url = f"{SKUS}/{sku['id']}"

    r = api.patch(url, json={"name": "renamed without a precondition"})
    assert r.status_code == 400, r.text
    assert any(v.get("subject") == "If-Match" for v in violations(r.json())), r.text

    r = api.patch(url, json={"name": "renamed"}, headers={"If-Match": '"99"'})
    assert r.status_code == 409, r.text
    assert problem_code(r.json()) == "STALE_REVISION"

    r = api.patch(
        url,
        json={"name": "renamed at its tag", "unit": "seat"},
        headers={"If-Match": etag},
    )
    assert r.status_code == 200, r.text
    edited = r.json()
    assert edited["name"] == "renamed at its tag"
    assert edited["unit"] == "seat"
    assert edited["revision"] > sku["revision"]
    # The write's own answer is the state a following read serves.
    assert api.get(url).json()["sku"]["name"] == edited["name"]


def test_publish_needs_an_independent_approval_and_records_a_version(api, reviewer):
    """The publish is one approval unit; applying it appends version 1 (AC #9)."""
    _set_default_quorum(api, 1)
    _body, sku, _etag = _create(api)
    url = f"{SKUS}/{sku['id']}"

    r = api.post(f"{url}/submit", json={"note": "e2e publish"})
    assert r.status_code == 200, r.text
    receipt = r.json()
    assert receipt["applied"] is False
    unit = receipt["unit"]
    assert unit["kind"] == "sku_publish"
    assert unit["state"] == "pending"
    assert unit["quorum_required"] == 1
    assert unit["submit_note"] == "e2e publish"
    # Submitting locks the SKU: still a draft, with the unit pending against it.
    assert receipt["sku"]["lifecycle"] == "draft"
    assert receipt["sku"]["pending_unit_id"] == unit["id"]

    # The submitter (also the SKU's creator) is excluded from approval.
    r = api.post(
        f"{PRODUCTS}/approval-units/{unit['id']}/approve",
        json={"generation": unit["generation"]},
    )
    assert r.status_code == 403, r.text
    assert problem_code(r.json()) == "SOD_VIOLATION"

    # An independent reviewer sees the unit and may approve it.
    r = reviewer.get(f"{PRODUCTS}/approval-units/{unit['id']}")
    assert r.status_code == 200, r.text
    assert r.json()["caller_can_approve"] is True
    assert r.json()["caller_can_reject"] is True

    r = reviewer.post(
        f"{PRODUCTS}/approval-units/{unit['id']}/approve",
        json={"generation": unit["generation"]},
    )
    assert r.status_code == 200, r.text
    assert r.json()["outcome"] == "applied"
    assert r.json()["unit"]["state"] == "approved"

    published = api.get(url).json()["sku"]
    assert published["lifecycle"] == "published"
    assert published["published_version"] == 1
    assert published["pending_unit_id"] is None

    r = api.get(f"{url}/versions")
    assert r.status_code == 200, r.text
    [version] = r.json()
    assert version["published_version"] == 1

    # The dated read serves the version in force and refuses a date before it.
    effective = version["effective_from"]
    r = api.get(f"{url}/versions/as-of", params={"date": effective})
    assert r.status_code == 200, r.text
    assert r.json()["published_version"] == 1

    earlier = datetime.date.fromisoformat(effective) - datetime.timedelta(days=1)
    r = api.get(f"{url}/versions/as-of", params={"date": earlier.isoformat()})
    assert r.status_code == 404, r.text
    assert problem_code(r.json()) == "NO_VERSION_IN_FORCE"


def test_usage_sku_cannot_publish_without_a_meter(api):
    """AC #5: a usage SKU without its type is refused before any version exists."""
    _body, sku, _etag = _create(api, type="usage")
    url = f"{SKUS}/{sku['id']}"

    r = api.post(f"{url}/submit", json={})
    assert r.status_code == 400, r.text
    assert problem_code(r.json()) == "USAGE_NEEDS_METER"
    assert any(
        v.get("subject") == "usage_type_ref" and v.get("type") == "USAGE_NEEDS_METER"
        for v in violations(r.json())
    ), r.text

    # Nothing was published: the SKU is still a draft with no versions.
    assert api.get(url).json()["sku"]["lifecycle"] == "draft"
    assert api.get(f"{url}/versions").json() == []


def test_category_cannot_retire_while_a_live_sku_names_it(api):
    """A flat category retires only when no draft, published or deprecated SKU holds it."""
    category = {"code": f"cat{uuid.uuid4().hex[:12]}", "name": "E2E category"}
    r = api.post(CATEGORIES, json=category)
    assert r.status_code == 201, r.text
    category_id = r.json()["id"]

    _body, sku, etag = _create(api, category_id=category_id)
    url = f"{SKUS}/{sku['id']}"

    r = api.get(f"{CATEGORIES}/{category_id}")
    assert r.status_code == 200, r.text
    assert r.json()["sku_count"] == 1

    r = api.post(f"{CATEGORIES}/{category_id}/retire")
    assert r.status_code == 409, r.text
    assert problem_code(r.json()) == "CATEGORY_IN_USE"

    # Clearing the SKU's category releases it (P-D-196: null is no category).
    r = api.patch(url, json={"category_id": None}, headers={"If-Match": etag})
    assert r.status_code == 200, r.text
    assert r.json()["category_id"] is None

    r = api.post(f"{CATEGORIES}/{category_id}/retire")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "retired"
    assert api.get(f"{CATEGORIES}/{category_id}").json()["sku_count"] == 0
