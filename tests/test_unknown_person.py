"""A person the app has not created yet (found live 26 Nov 2026).

With an app key and a user the app never created, the API answers 404 `user-not-found-in-app`. Search then returns []
without a warning; the first add creates the person (`POST /v1/users`, no email) and saves.
"""

import json

import httpx
import pytest
from harny import HarnyAPIError, HarnyClient

from strands_harny import HarnyMemoryStore

NOT_FOUND = {"code": "user-not-found-in-app", "status": 404, "debugMessage": "No such user in this app.", "data": None}
RECALL = {"asOf": "2026-11-27T00:00:00Z", "usedEvidenceTokens": 0, "results": []}
USER = {
    "id": "00000000-0000-4000-8000-000000000001",
    "app_id": "00000000-0000-4000-8000-000000000002",
    "identifier": "nadia",
    "identifier_type": "app_id",
    "email": None,
    "email_trust_level": "unverified",
    "identity_provider": None,
    "created_at": "2026-11-27T00:00:00Z",
    "vault_initialized": True,
}


def new_app(create_status: int = 201):
    """A real ``harny.HarnyClient`` over a MockTransport where nobody exists until ``POST /v1/users`` creates them."""
    people: set[str] = set()
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(f"{request.method} {request.url.path}")
        if request.url.path == "/v1/users":
            body = json.loads(request.content)
            assert body == {"identifier": "nadia", "identifier_type": "app_id"}
            assert "x-harny-user" not in request.headers
            if create_status == 201:
                people.add(body["identifier"])
                return httpx.Response(201, json={"user": USER, "api_key_id": None, "api_key": None})
            return httpx.Response(create_status, json={"detail": {"error_code": "forbidden", "message": "no"}})
        if request.headers.get("x-harny-user") not in people:
            return httpx.Response(404, json=NOT_FOUND)
        if request.url.path.endswith("/memory/recall"):
            return httpx.Response(200, json=RECALL)
        return httpx.Response(202, json={"ingestionId": "ing-1", "sourceId": "s", "status": "processing"})

    client = HarnyClient(api_key="fsa_test_key_not_real", base_url="https://harny.invalid")
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="https://harny.invalid/v1")
    client._get_http = lambda: http  # type: ignore[method-assign]
    return client, seen


class OldSdk:
    """harny 0.1.8 as published: the same client without ``ensure_user``."""

    def __init__(self, inner):
        self._inner = inner

    def __getattr__(self, name):
        if name == "ensure_user":
            raise AttributeError(name)
        return getattr(self._inner, name)


@pytest.mark.parametrize("wrap", [lambda c: c, OldSdk], ids=["sdk-with-ensure_user", "sdk-0.1.8"])
async def test_first_add_creates_the_person_then_saves(wrap):
    client, seen = new_app()
    store = HarnyMemoryStore(user="nadia", client=wrap(client))
    receipt = await store.add("Nadia prefers async standups.")
    assert receipt.ingestionId == "ing-1"
    assert seen == ["POST /v1/memory/ingest", "POST /v1/users", "POST /v1/memory/ingest"]


async def test_search_for_an_unknown_person_is_empty_and_quiet(caplog):
    client, seen = new_app()
    assert await HarnyMemoryStore(user="nadia", client=client).search("budget?") == []
    assert seen == ["POST /v1/memory/recall"]
    assert "recall failed" not in caplog.text


async def test_a_failed_create_raises(caplog):
    client, seen = new_app(create_status=403)
    with pytest.raises(HarnyAPIError):
        await HarnyMemoryStore(user="nadia", client=client).add("x")
    assert seen == ["POST /v1/memory/ingest", "POST /v1/users"]
