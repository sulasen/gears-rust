"""GitHub Mirror E2E surface: the gear boots on the shared E2E server and
answers both of its REST surfaces from the local store.

Nothing here talks to GitHub. The mirror only fills its normalized store from a
sync, and a sync reaches out to the live GitHub API, so what an offline suite can
pin is the part of the surface that does not depend on synchronized rows:

- The gear started and its extended surface answers: ``/github-mirror/v1/health``
  is anonymous and names the gear, and the repository, sync-status and session
  listings page the tenant's own (empty) store
  (``cpt-cf-github-mirror-fr-extended-api``).
- The GitHub-compatible surface answers from the local store and keeps GitHub's
  shape: ``GET /user`` answers as the mirror itself, ``GET /user/repos`` is a
  GitHub-style JSON array, and an unknown repository is a GitHub-shaped 404 whose
  JSON body carries ``message`` and ``documentation_url`` so an Octokit-style
  client can read it after only a base-URL swap
  (``cpt-cf-github-mirror-fr-github-compat-api``,
  ``cpt-cf-github-mirror-interface-github-compat-rest``).
- The platform's access control applies to both surfaces: an anonymous request
  is refused, and a second tenant reads its own empty page rather than another
  tenant's rows (``cpt-cf-github-mirror-fr-access-control``,
  ``cpt-cf-github-mirror-fr-multi-tenancy``).
- The sync entry point validates its path before doing anything: a malformed
  owner is refused 400 and no upstream request is made
  (``cpt-cf-github-mirror-interface-extended-rest``).

A build that cannot start the gear is red, not skipped: the routes never answer
200 in that case.
"""

from __future__ import annotations

import httpx
import pytest

REQUEST_TIMEOUT = 10.0

# Names no mirror could hold (GitHub logins are ASCII letters, digits, '.', '_'
# and '-'), so every read of them is an unknown-repository read.
UNKNOWN_OWNER = "e2e-nonexistent-owner"
UNKNOWN_REPO = "e2e-nonexistent-repo"

# GitHub's own documentation home, which the mirror restates in its
# GitHub-compatible error bodies (routes::GITHUB_DOCS_URL).
GITHUB_DOCS_URL = "https://docs.github.com/rest"


@pytest.fixture
def api(base_url, auth_headers):
    """An authenticated client against the shared E2E server."""
    with httpx.Client(
        base_url=base_url, timeout=REQUEST_TIMEOUT, headers=auth_headers
    ) as client:
        yield client


class TestExtendedSurface:
    """The gear's own ``/github-mirror/v1`` surface (PRD 5.9)."""

    @pytest.mark.smoke
    def test_health_is_anonymous_and_names_the_gear(self, base_url):
        # `/health` is `.anonymous()`, so it answers without a token even
        # though the gateway requires authentication by default.
        with httpx.Client(base_url=base_url, timeout=REQUEST_TIMEOUT) as client:
            resp = client.get("/github-mirror/v1/health")

        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["gear"] == "github-mirror"
        assert body["version"], "the gear reports its version"
        # The anonymous body is the gear's identity and nothing else: the
        # configured upstream host is deployment detail.
        assert "api_base_url" not in body

    @pytest.mark.smoke
    def test_repos_lists_the_tenant_store(self, api):
        resp = api.get("/github-mirror/v1/repos")

        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert isinstance(body.get("items"), list)

    def test_sync_status_lists_the_tenant_store(self, api):
        resp = api.get("/github-mirror/v1/sync-status")

        assert resp.status_code == 200, resp.text
        assert isinstance(resp.json().get("items"), list)

    def test_sessions_lists_the_tenant_store(self, api):
        resp = api.get("/github-mirror/v1/sessions")

        assert resp.status_code == 200, resp.text
        assert isinstance(resp.json().get("items"), list)

    def test_sync_refuses_a_malformed_owner_before_any_upstream_call(self, api):
        # A space is outside GitHub's [A-Za-z0-9._-] set, so the path check
        # answers 400 before the sync is queued — nothing reaches GitHub.
        resp = api.post("/github-mirror/v1/repos/bad%20owner/repo/sync")

        assert resp.status_code == 400, resp.text
        assert resp.headers["content-type"].startswith("application/problem+json"), (
            "the gear's own surface keeps the platform's RFC-9457 error body"
        )


class TestGitHubCompatibleSurface:
    """The GitHub-compatible root surface (PRD 5.8)."""

    def test_authenticated_user_answers_as_the_mirror(self, api):
        resp = api.get("/user")

        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["login"] == "github-mirror"
        assert body["type"] == "Bot"

    def test_user_repos_is_a_github_shaped_list(self, api):
        resp = api.get("/user/repos")

        assert resp.status_code == 200, resp.text
        assert isinstance(resp.json(), list)

    def test_unknown_repository_is_a_github_shaped_404(self, api):
        resp = api.get(f"/repos/{UNKNOWN_OWNER}/{UNKNOWN_REPO}")

        assert resp.status_code == 404, resp.text
        # A GitHub client reads `message` out of an application/json body
        # (Octokit also reads `documentation_url`); the platform's
        # problem+json would not parse the same way.
        assert resp.headers["content-type"].startswith("application/json"), resp.headers
        body = resp.json()
        assert isinstance(body.get("message"), str) and body["message"]
        assert body.get("documentation_url") == GITHUB_DOCS_URL

    def test_unknown_repository_issues_is_a_github_shaped_404(self, api):
        resp = api.get(f"/repos/{UNKNOWN_OWNER}/{UNKNOWN_REPO}/issues")

        assert resp.status_code == 404, resp.text
        assert isinstance(resp.json().get("message"), str)


class TestAccessControl:
    """Authentication and tenancy (PRD 5.11)."""

    def test_anonymous_repo_list_is_refused(self, base_url):
        with httpx.Client(base_url=base_url, timeout=REQUEST_TIMEOUT) as client:
            resp = client.get("/github-mirror/v1/repos")

        assert resp.status_code == 401, resp.text

    def test_anonymous_compat_route_is_refused(self, base_url):
        with httpx.Client(base_url=base_url, timeout=REQUEST_TIMEOUT) as client:
            resp = client.get("/user")

        assert resp.status_code == 401, resp.text

    def test_a_second_tenant_reads_its_own_store(self, base_url):
        # Tenant B is a different tenant than the fixture token. The read is
        # served, and its page is empty: nothing here syncs a repository, so a
        # row in it would mean tenant A's store leaked across the tenant
        # boundary.
        headers = {"Authorization": "Bearer e2e-token-tenant-b"}
        with httpx.Client(
            base_url=base_url, timeout=REQUEST_TIMEOUT, headers=headers
        ) as client:
            resp = client.get("/github-mirror/v1/repos")

        assert resp.status_code == 200, resp.text
        assert resp.json().get("items") == []
