"""Board paging — the pure page-merge transform plus a respx-mocked walk of the
paged `/v1/cards/` surface mirroring load_board → load_more exactly."""

from __future__ import annotations

import httpx
import respx

from reflex_mymind import api
from reflex_mymind.state.board import PAGE_SIZE, apply_page

BASE = api.API_BASE
TOKEN = "tok-123"


def _card(card_id: str) -> api.Card:
    return api.Card(id=card_id)


def _cards(*ids: str) -> list[api.Card]:
    return [_card(i) for i in ids]


# --- pure transform ---------------------------------------------------------


def test_apply_page_appends_and_advances_offset():
    cards, offset, has_more = apply_page(_cards("1", "2"), _cards("3", "4"), 2, 10)
    assert [c.id for c in cards] == ["1", "2", "3", "4"]
    assert offset == 4
    assert has_more is True


def test_apply_page_merges_without_duplicates():
    # An optimistic capture prepended "0" locally, shifting server offsets — the
    # next page re-serves "2". It must not render twice, but offset still
    # advances by the raw page length (server-side position).
    cards, offset, has_more = apply_page(_cards("0", "1", "2"), _cards("2", "3"), 2, 4)
    assert [c.id for c in cards] == ["0", "1", "2", "3"]
    assert offset == 4
    assert has_more is False


def test_apply_page_exhaustion_clears_has_more():
    _, offset, has_more = apply_page(_cards("1"), _cards("2"), 1, 2)
    assert offset == 2
    assert has_more is False


def test_apply_page_empty_page_exhausts_even_if_total_disagrees():
    # A deletion mid-walk can leave total stale; an empty page must never loop.
    cards, offset, has_more = apply_page(_cards("1"), [], 1, 99)
    assert [c.id for c in cards] == ["1"]
    assert offset == 1
    assert has_more is False


def test_apply_page_from_empty_resets_paging():
    # load_board (and thus every view/filter switch) merges into a fresh list at
    # offset 0 — prior paging state cannot leak through.
    cards, offset, has_more = apply_page([], _cards("9"), 0, 1)
    assert [c.id for c in cards] == ["9"]
    assert offset == 1
    assert has_more is False


# --- paged walk over the mocked api ----------------------------------------


def _paged_api(ids: list[str]):
    """Serve `ids` through the real `/v1/cards/` shape, honouring limit/offset."""

    def respond(request: httpx.Request) -> httpx.Response:
        limit = int(request.url.params["limit"])
        offset = int(request.url.params["offset"])
        page = ids[offset : offset + limit]
        return httpx.Response(200, json={"cards": [{"id": i} for i in page], "total": len(ids)})

    return respond


@respx.mock
async def test_paged_walk_reaches_the_full_corpus():
    corpus = [f"c{i}" for i in range(PAGE_SIZE * 2 + 50)]  # 2 full pages + remainder
    route = respx.get(f"{BASE}/v1/cards/").mock(side_effect=_paged_api(corpus))

    # load_board: fresh list, offset 0
    page, total = await api.list_cards(TOKEN, limit=PAGE_SIZE)
    cards, offset, has_more = apply_page([], page, 0, total)

    # load_more until exhausted
    while has_more:
        page, total = await api.list_cards(TOKEN, limit=PAGE_SIZE, offset=offset)
        cards, offset, has_more = apply_page(cards, page, offset, total)

    assert [c.id for c in cards] == corpus  # rendered total equals api total, in order
    offsets = [int(c.request.url.params["offset"]) for c in route.calls]
    assert offsets == [0, PAGE_SIZE, PAGE_SIZE * 2]
    assert all(int(c.request.url.params["limit"]) == PAGE_SIZE for c in route.calls)
