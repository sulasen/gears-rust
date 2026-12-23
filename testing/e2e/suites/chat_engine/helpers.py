"""Shared assertions for the Chat Engine E2E suite.

Chat Engine maps its domain errors onto the platform's canonical RFC-9457
``Problem`` type (``gears/chat-engine/chat-engine/src/api/rest/error.rs``), so
the error contract is asserted here once instead of in every test.
"""
from __future__ import annotations

PROBLEM_TYPE = "gts://gts.cf.core.errors.err.v1~cf.core.err.{category}.v1~"


def problem_type(category: str) -> str:
    return PROBLEM_TYPE.format(category=category)


def assert_problem(resp, status: int, category: str) -> dict:
    """Check a canonical problem response and return its body."""
    assert resp.status_code == status, resp.text
    content_type = resp.headers.get("content-type", "")
    assert content_type.startswith("application/problem+json"), content_type
    body = resp.json()
    assert body["type"] == problem_type(category), body
    assert body["status"] == status, body
    return body
