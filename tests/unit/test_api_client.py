"""respx-mocked coverage of every ``reflex_mymind.api`` route.

For each client function we assert the HTTP method, the ``/v1`` path, the
``Authorization: Bearer`` header (auth routes excepted), the request payload/params,
and that the response parses into the expected Pydantic model. No network, no app.
"""

from __future__ import annotations

import json

import httpx
import respx

from reflex_mymind import api

BASE = api.API_BASE
TOKEN = "tok-123"


def _body(request: httpx.Request) -> dict:
    return json.loads(request.content)


@respx.mock
async def test_signup_posts_credentials_and_returns_token():
    route = respx.post(f"{BASE}/v1/auth/signup").mock(
        return_value=httpx.Response(200, json={"token": "jwt-abc"})
    )
    token = await api.signup("a@b.com", "pw")
    assert token == "jwt-abc"
    req = route.calls.last.request
    assert req.method == "POST"
    assert req.url.path == "/v1/auth/signup"
    assert "authorization" not in req.headers  # auth routes carry no bearer
    assert _body(req) == {"email": "a@b.com", "password": "pw"}


@respx.mock
async def test_signin_posts_credentials_and_returns_token():
    route = respx.post(f"{BASE}/v1/auth/signin").mock(
        return_value=httpx.Response(200, json={"token": "jwt-xyz"})
    )
    token = await api.signin("a@b.com", "pw")
    assert token == "jwt-xyz"
    req = route.calls.last.request
    assert req.url.path == "/v1/auth/signin"
    assert _body(req) == {"email": "a@b.com", "password": "pw"}


@respx.mock
async def test_list_cards_maps_params_auth_and_parses_models():
    route = respx.get(f"{BASE}/v1/cards/").mock(
        return_value=httpx.Response(200, json={"cards": [{"id": "1", "type": "note"}], "total": 7})
    )
    cards, total = await api.list_cards(TOKEN, view="archived", type="video", tag="fun")
    assert total == 7
    assert [c.id for c in cards] == ["1"]
    assert isinstance(cards[0], api.Card)
    req = route.calls.last.request
    assert req.method == "GET"
    assert req.url.path == "/v1/cards/"
    assert req.headers["authorization"] == f"Bearer {TOKEN}"
    params = dict(req.url.params)
    assert params == {
        "view": "archived",
        "type": "video",
        "tag": "fun",
        "limit": "100",
        "offset": "0",
    }


@respx.mock
async def test_list_cards_omits_blank_filters():
    route = respx.get(f"{BASE}/v1/cards/").mock(
        return_value=httpx.Response(200, json={"cards": [], "total": 0})
    )
    await api.list_cards(TOKEN)
    params = dict(route.calls.last.request.url.params)
    assert "type" not in params and "tag" not in params


@respx.mock
async def test_get_card():
    route = respx.get(f"{BASE}/v1/cards/abc").mock(
        return_value=httpx.Response(200, json={"id": "abc", "title": "Hi"})
    )
    card = await api.get_card(TOKEN, "abc")
    assert isinstance(card, api.Card)
    assert card.id == "abc" and card.title == "Hi"
    req = route.calls.last.request
    assert req.method == "GET"
    assert req.url.path == "/v1/cards/abc"
    assert req.headers["authorization"] == f"Bearer {TOKEN}"


@respx.mock
async def test_create_card_posts_payload_and_parses():
    route = respx.post(f"{BASE}/v1/cards/").mock(
        return_value=httpx.Response(200, json={"id": "new", "type": "note"})
    )
    payload = {"type": "note", "content": "hey"}
    card = await api.create_card(TOKEN, payload)
    assert isinstance(card, api.Card) and card.id == "new"
    req = route.calls.last.request
    assert req.method == "POST"
    assert req.url.path == "/v1/cards/"
    assert req.headers["authorization"] == f"Bearer {TOKEN}"
    assert _body(req) == payload


@respx.mock
async def test_patch_card_sends_payload_and_returns_none():
    route = respx.patch(f"{BASE}/v1/cards/abc").mock(return_value=httpx.Response(200))
    payload = {"title": "T", "content": "C", "tags": ["x"]}
    result = await api.patch_card(TOKEN, "abc", payload)
    assert result is None
    req = route.calls.last.request
    assert req.method == "PATCH"
    assert req.url.path == "/v1/cards/abc"
    assert _body(req) == payload


@respx.mock
async def test_delete_card():
    route = respx.delete(f"{BASE}/v1/cards/abc").mock(return_value=httpx.Response(200))
    assert await api.delete_card(TOKEN, "abc") is None
    req = route.calls.last.request
    assert req.method == "DELETE"
    assert req.url.path == "/v1/cards/abc"
    assert req.headers["authorization"] == f"Bearer {TOKEN}"


@respx.mock
async def test_archive_card():
    route = respx.post(f"{BASE}/v1/cards/abc/archive").mock(return_value=httpx.Response(200))
    assert await api.archive_card(TOKEN, "abc") is None
    req = route.calls.last.request
    assert req.method == "POST"
    assert req.url.path == "/v1/cards/abc/archive"


@respx.mock
async def test_restore_card():
    route = respx.post(f"{BASE}/v1/cards/abc/restore").mock(return_value=httpx.Response(200))
    assert await api.restore_card(TOKEN, "abc") is None
    assert route.calls.last.request.url.path == "/v1/cards/abc/restore"


@respx.mock
async def test_search_maps_query_and_parses_cards_with_exact_ids():
    route = respx.get(f"{BASE}/v1/search/").mock(
        return_value=httpx.Response(
            200,
            json={"cards": [{"id": "s1"}, {"id": "s2"}], "exact_ids": ["s1"]},
        )
    )
    cards, exact_ids = await api.search(TOKEN, "coffee")
    assert [c.id for c in cards] == ["s1", "s2"]
    assert all(isinstance(c, api.Card) for c in cards)
    assert exact_ids == ["s1"]
    req = route.calls.last.request
    assert req.url.path == "/v1/search/"
    assert dict(req.url.params) == {"q": "coffee"}
    assert req.headers["authorization"] == f"Bearer {TOKEN}"


@respx.mock
async def test_search_defaults_exact_ids_to_empty():
    respx.get(f"{BASE}/v1/search/").mock(
        return_value=httpx.Response(200, json={"cards": [{"id": "s1"}]})
    )
    cards, exact_ids = await api.search(TOKEN, "coffee")
    assert [c.id for c in cards] == ["s1"]
    assert exact_ids == []


@respx.mock
async def test_similar_maps_k_param_and_parses_cards():
    route = respx.get(f"{BASE}/v1/cards/abc/similar").mock(
        return_value=httpx.Response(200, json={"cards": [{"id": "n1"}, {"id": "n2"}]})
    )
    cards = await api.similar(TOKEN, "abc", k=8)
    assert [c.id for c in cards] == ["n1", "n2"]
    assert all(isinstance(c, api.Card) for c in cards)
    req = route.calls.last.request
    assert req.url.path == "/v1/cards/abc/similar"
    assert dict(req.url.params) == {"k": "8"}
    assert req.headers["authorization"] == f"Bearer {TOKEN}"


@respx.mock
async def test_group_parses_cards():
    route = respx.get(f"{BASE}/v1/cards/abc/group").mock(
        return_value=httpx.Response(200, json={"cards": [{"id": "c1"}, {"id": "c2"}]})
    )
    cards = await api.group(TOKEN, "abc")
    assert [c.id for c in cards] == ["c1", "c2"]
    req = route.calls.last.request
    assert req.url.path == "/v1/cards/abc/group"
    assert req.headers["authorization"] == f"Bearer {TOKEN}"


@respx.mock
async def test_weave_posts_ids_and_parses_card():
    route = respx.post(f"{BASE}/v1/weave/").mock(
        return_value=httpx.Response(200, json={"id": "woven", "title": "Synthesis"})
    )
    card = await api.weave(TOKEN, ["a", "b"], intent="compare")
    assert isinstance(card, api.Card)
    assert card.id == "woven"
    req = route.calls.last.request
    assert req.url.path == "/v1/weave/"
    assert _body(req) == {"card_ids": ["a", "b"], "intent": "compare"}
    assert req.headers["authorization"] == f"Bearer {TOKEN}"


@respx.mock
async def test_weave_omits_blank_intent():
    respx.post(f"{BASE}/v1/weave/").mock(return_value=httpx.Response(200, json={"id": "woven"}))
    await api.weave(TOKEN, ["a", "b"])
    assert _body(respx.calls.last.request) == {"card_ids": ["a", "b"]}


@respx.mock
async def test_get_graph_parses_nodes_and_edges_with_in_alias():
    route = respx.get(f"{BASE}/v1/graph/").mock(
        return_value=httpx.Response(
            200,
            json={
                "nodes": [{"id": "a", "title": "A", "type": "note"}],
                "edges": [{"in": "a", "out": "b", "weight": 2.0}],
            },
        )
    )
    graph = await api.get_graph(TOKEN)
    assert isinstance(graph, api.GraphData)
    assert graph.nodes[0].id == "a"
    assert graph.edges[0].in_ == "a" and graph.edges[0].out == "b"
    assert route.calls.last.request.url.path == "/v1/graph/"
