"""Search state — semantic search-as-you-type over the corpus.

Every keystroke bumps a request sequence number and schedules a debounced search;
a search only renders if its sequence is still the latest when it returns, so a
slow response can never overwrite a newer query's results (design D3).
"""

from __future__ import annotations

import asyncio

import reflex as rx

from .. import api
from ..api import Card
from .auth import AuthState

DEBOUNCE_S = 0.35
MIN_CHARS = 2


# --- pure guards (importable without a running Reflex app) -----------------


def should_search(query: str) -> bool:
    """A query is searched only once it is at least ``MIN_CHARS`` characters."""
    return len(query.strip()) >= MIN_CHARS


def is_current(request_seq: int, latest_seq: int) -> bool:
    """A response may render only if no newer keystroke has superseded it."""
    return request_seq == latest_seq


class SearchState(rx.State):
    query: str = ""
    results: list[Card] = []
    exact_ids: list[str] = []
    loading: bool = False
    searched: bool = False
    seq: int = 0

    async def _token(self) -> str:
        return (await self.get_state(AuthState)).token

    @rx.var
    def exact_results(self) -> list[Card]:
        ids = set(self.exact_ids)
        return [c for c in self.results if c.id in ids]

    @rx.var
    def semantic_results(self) -> list[Card]:
        ids = set(self.exact_ids)
        return [c for c in self.results if c.id not in ids]

    @rx.var
    def has_results(self) -> bool:
        return len(self.results) > 0

    @rx.event
    def set_query(self, v: str):
        self.query = v
        self.seq += 1
        if not should_search(v):
            self.results = []
            self.exact_ids = []
            self.searched = False
            self.loading = False
            return
        return SearchState.run_search(self.seq)

    @rx.event(background=True)
    async def run_search(self, seq: int):
        await asyncio.sleep(DEBOUNCE_S)
        async with self:
            if not is_current(seq, self.seq):
                return  # superseded during the debounce window
            q = self.query.strip()
            if not should_search(q):
                return
            self.loading = True
            self.searched = True
            token = await self._token()
        try:
            cards, exact_ids = await api.search(token, q)
        except api.ApiError as exc:
            async with self:
                self.loading = False
                if exc.unauthorized:
                    (await self.get_state(AuthState)).token = ""
                    return rx.redirect("/login")
            return
        async with self:
            if not is_current(seq, self.seq):
                return  # a newer query landed first; drop this stale response
            self.results = cards
            self.exact_ids = exact_ids
            self.loading = False

    @rx.event
    def search_on_key(self, key: str):
        # Enter forces an immediate (still-debounced) search of the current text.
        if key == "Enter":
            self.seq += 1
            return SearchState.run_search(self.seq)

    @rx.event
    def clear(self):
        self.query = ""
        self.results = []
        self.exact_ids = []
        self.searched = False
        self.seq += 1

    @rx.event
    def weave_results(self):
        """Weave the top results of the current query into a new card on the board."""
        from .board import BoardState

        ids = [c.id for c in self.results[:6]]
        if len(ids) < 2:
            return
        return [BoardState.weave_cards(ids), rx.redirect("/")]
